package app.daypilot.wake

import android.annotation.SuppressLint
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.ServiceInfo
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.net.Uri
import android.os.BatteryManager
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import com.k2fsa.sherpa.onnx.FeatureConfig
import com.k2fsa.sherpa.onnx.KeywordSpotter
import com.k2fsa.sherpa.onnx.KeywordSpotterConfig
import com.k2fsa.sherpa.onnx.OnlineModelConfig
import com.k2fsa.sherpa.onnx.OnlineTransducerModelConfig
import kotlin.concurrent.thread

private const val TAG = "DayPilotWake"
private const val LISTENING = 10
private const val WOKEN = 11
private const val RATE = 16_000
private const val LONGEST_TALK = 90_000L

/**
 * Listens for "Okay DayPilot" with a small model on the phone. The sound is thrown away at once:
 * nothing is stored and nothing is sent.
 */
class WakeService : Service() {
  private val main = Handler(Looper.getMainLooper())
  private var ears: Ears? = null
  private var onlyCharging = false
  private var talking = false  // the assistant has the microphone now

  companion object {
    @Volatile private var running: WakeService? = null
    @Volatile private var woken = false

    fun takeWoken(): Boolean = woken.also { woken = false }

    /** The Talk screen needs the microphone. */
    fun pause() {
      running?.let { it.main.post { it.makeRoom() } }
    }

    fun resume() {
      running?.let { it.main.post { it.talkIsOver() } }
    }
  }

  private val power = object : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) = update()
  }

  override fun onCreate() {
    super.onCreate()
    running = this
    registerReceiver(power, IntentFilter().apply {
      addAction(Intent.ACTION_POWER_CONNECTED)
      addAction(Intent.ACTION_POWER_DISCONNECTED)
    })
  }

  override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
    onlyCharging = intent?.getBooleanExtra("onlyCharging", false) ?: onlyCharging
    try {
      val type = if (Build.VERSION.SDK_INT >= 30) ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE else 0
      ServiceCompat.startForeground(this, LISTENING, listeningSign(), type)
    } catch (e: Exception) {
      // Android refuses the microphone while the app is closed. Opening DayPilot starts it again.
      Log.w(TAG, "may not listen now", e)
      stopSelf()
      return START_NOT_STICKY
    }
    update()
    return START_NOT_STICKY
  }

  override fun onDestroy() {
    running = null
    unregisterReceiver(power)
    main.removeCallbacksAndMessages(null)
    ears?.stop()
    ears = null
    super.onDestroy()
  }

  override fun onBind(intent: Intent?): IBinder? = null

  /** Listens if it should, and lets go of the microphone if it shouldn't. */
  private fun update() {
    val should = !talking && (!onlyCharging || isCharging())
    if (should && ears == null) ears = Ears(this) { main.post { heard() } }.also { it.start() }
    if (!should) {
      ears?.stop()
      ears = null
    }
  }

  private fun isCharging(): Boolean {
    val battery = registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
    return (battery?.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0) ?: 0) != 0
  }

  private fun heard() {
    if (talking) return
    woken = true
    makeRoom()
    showAssistant()
  }

  /** Lets go of the microphone. If the app never says that the talk is over, it listens again anyway. */
  private fun makeRoom() {
    talking = true
    update()
    main.removeCallbacksAndMessages(null)
    main.postDelayed({ talkIsOver() }, LONGEST_TALK)
  }

  private fun talkIsOver() {
    main.removeCallbacksAndMessages(null)
    getSystemService(NotificationManager::class.java).cancel(WOKEN)
    talking = false
    woken = false
    update()
  }

  // ---------------------------------------------------------- what I see

  private fun channel(id: String, name: String, importance: Int) {
    if (Build.VERSION.SDK_INT < 26) return
    val channel = NotificationChannel(id, name, importance)
    channel.setSound(null, null)
    getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
  }

  private fun screen(path: String, code: Int): PendingIntent = PendingIntent.getActivity(
    this, code,
    Intent(Intent.ACTION_VIEW, Uri.parse("daypilot:///$path"))
      .setPackage(packageName)
      .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP),
    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)

  private fun listeningSign(): Notification {
    channel("wake", "Listening for Okay DayPilot", NotificationManager.IMPORTANCE_LOW)
    return NotificationCompat.Builder(this, "wake")
      .setSmallIcon(android.R.drawable.ic_btn_speak_now)
      .setContentTitle("Say “Okay DayPilot”")
      .setContentText(if (onlyCharging) "Listens while the phone is charging" else "Only this phone listens. Nothing is sent")
      .setOngoing(true)
      .setContentIntent(screen("settings", 20))
      .build()
  }

  /** On a locked phone this opens the assistant at once. While I use the phone, it appears at the top. */
  @SuppressLint("MissingPermission")
  private fun showAssistant() {
    // Lights the screen, also on phones that show only a notification.
    @Suppress("DEPRECATION")
    getSystemService(PowerManager::class.java)
      .newWakeLock(PowerManager.SCREEN_BRIGHT_WAKE_LOCK or PowerManager.ACQUIRE_CAUSES_WAKEUP, "daypilot:woken")
      .acquire(5_000)
    channel("woken", "Okay DayPilot", NotificationManager.IMPORTANCE_HIGH)
    val open = screen("wake", 21)
    val notification = NotificationCompat.Builder(this, "woken")
      .setSmallIcon(android.R.drawable.ic_btn_speak_now)
      .setContentTitle("DayPilot is listening")
      .setContentText("Tap to speak")
      .setCategory(NotificationCompat.CATEGORY_CALL)
      .setPriority(NotificationCompat.PRIORITY_MAX)
      .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
      .setAutoCancel(true)
      .setContentIntent(open)
      .setFullScreenIntent(open, true)
      .build()
    getSystemService(NotificationManager::class.java).notify(WOKEN, notification)
    // If DayPilot is on the screen already, no notification is needed.
    try { open.send() } catch (e: PendingIntent.CanceledException) { Log.w(TAG, "couldn't open", e) }
  }
}

/** The microphone and the model, on a thread of their own. */
private class Ears(private val context: Context, private val onWake: () -> Unit) {
  @Volatile private var on = true
  private var work: Thread? = null

  fun start() {
    work = thread(name = "wake-word", priority = Thread.NORM_PRIORITY - 1) {
      try { listen() } catch (e: Exception) { Log.e(TAG, "stopped listening", e) }
    }
  }

  /** Waits until the microphone is free, because the assistant needs it next. */
  fun stop() {
    on = false
    work?.join(1_000)
  }

  @SuppressLint("MissingPermission")  // checked before the service starts
  private fun listen() {
    val lock = context.getSystemService(PowerManager::class.java)
      .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "daypilot:wake")
    val size = maxOf(RATE / 5 * 2, AudioRecord.getMinBufferSize(
      RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT))
    val mic = AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, RATE,
      AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, size * 2)
    val model = KeywordSpotter(context.assets, settings())
    val stream = model.createStream("")
    var heard = false
    try {
      lock.acquire()
      mic.startRecording()
      val piece = ShortArray(RATE / 5)  // a fifth of a second
      while (on && !heard) {
        val count = mic.read(piece, 0, piece.size)
        if (count < 0) throw IllegalStateException("microphone error $count")
        stream.acceptWaveform(FloatArray(count) { piece[it] / 32768f }, RATE)
        while (!heard && model.isReady(stream)) {
          model.decode(stream)
          heard = model.getResult(stream).keyword.isNotBlank()
        }
      }
    } finally {
      runCatching { mic.stop() }
      mic.release()
      stream.release()
      model.release()
      lock.release()
    }
    if (heard && on) onWake()
  }

  private fun settings() = KeywordSpotterConfig(
    featConfig = FeatureConfig(sampleRate = RATE, featureDim = 80),
    modelConfig = OnlineModelConfig(
      transducer = OnlineTransducerModelConfig(
        encoder = "wake/encoder.onnx", decoder = "wake/decoder.onnx", joiner = "wake/joiner.onnx"),
      tokens = "wake/tokens.txt",
      numThreads = 1),
    keywordsFile = "wake/keywords.txt",
    // Chosen by a test with 60 computer voices: it heard 104 of 120 in a quiet room and 93 of 120 with noise.
    // Similar sentences, such as "Okay, the pilot landed", woke it once in 240 tries.
    // keywords.txt also has spellings of what the model often understands instead.
    keywordsScore = 3.5f,
    keywordsThreshold = 0.05f)
}
