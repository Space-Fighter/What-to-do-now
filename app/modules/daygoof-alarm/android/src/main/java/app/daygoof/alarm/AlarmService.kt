package app.daygoof.alarm

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.media.AudioAttributes
import android.media.AudioManager
import android.media.MediaPlayer
import android.net.Uri
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import android.os.UserManager
import android.os.VibrationEffect
import android.os.Vibrator
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import java.io.File
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat

private const val NOTIFICATION_ID = 1
private const val STOP = "stop"
private const val CHANNEL = "alarm"
private const val FIRST_WORDS_AFTER = 6_000L
private const val REPEAT_WORDS_AFTER = 60_000L
private const val LONGEST_SPEECH = 60_000L

/** Rings, and doesn't stop until I press Done, Snooze or Skip. */
class AlarmService : Service() {
  private val handler = Handler(Looper.getMainLooper())
  private val alarmSound = AudioAttributes.Builder()
    .setUsage(AudioAttributes.USAGE_ALARM)
    .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
    .build()
  private var player: MediaPlayer? = null
  private var voice: TextToSpeech? = null
  private var natural: MediaPlayer? = null

  companion object {
    /** The id of the alarm that is ringing now. */
    @Volatile var ringing: String? = null
      private set
  }

  override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
    if (intent?.action == STOP) {
      ringing?.let { AlarmClock(this).forget(it) }  // or it rings again after unlocking
      stopSelf()
      return START_NOT_STICKY
    }
    val alarm = intent?.getStringExtra("id")?.let { AlarmClock(this).find(it) }
    startForegroundNow(alarm)
    if (alarm == null) {
      stopSelf()
      return START_NOT_STICKY
    }
    quiet()  // if an older alarm is still ringing, this one takes over
    ringing = alarm.id
    raiseVolumeIfMuted()
    player = ring(alarm.sound)
    vibrate()
    prepareVoice(alarm)
    showIfAppIsOpen(alarm)
    return START_REDELIVER_INTENT
  }

  override fun onDestroy() {
    quiet()
    ringing = null
    super.onDestroy()
  }

  override fun onBind(intent: Intent?): IBinder? = null

  // ---------------------------------------------------------- the sound

  /** The sound I chose. If it can't be played, the ring inside the app. */
  private fun ring(sound: String): MediaPlayer? =
    listOfNotNull(soundUri(this, sound), soundUri(this, "")).firstNotNullOfOrNull(::play)

  private fun play(sound: Uri): MediaPlayer? {
    val player = MediaPlayer()
    return try {
      player.setAudioAttributes(alarmSound)
      player.setWakeMode(this, PowerManager.PARTIAL_WAKE_LOCK)
      player.setDataSource(this, sound)
      player.isLooping = true
      player.prepare()
      player.start()
      player
    } catch (e: Exception) {
      player.release()
      null
    }
  }

  private fun raiseVolumeIfMuted() {
    val audio = getSystemService(AudioManager::class.java)
    if (audio.getStreamVolume(AudioManager.STREAM_ALARM) == 0) {
      val loudEnough = audio.getStreamMaxVolume(AudioManager.STREAM_ALARM) * 7 / 10
      try {
        audio.setStreamVolume(AudioManager.STREAM_ALARM, loudEnough, 0)
      } catch (e: SecurityException) {
        // "Total silence" is on. Android doesn't let any app change that.
      }
    }
  }

  @Suppress("DEPRECATION")
  private fun vibrate() {
    val pattern = longArrayOf(0, 600, 400)
    val vibrator = getSystemService(Context.VIBRATOR_SERVICE) as Vibrator
    if (Build.VERSION.SDK_INT >= 26) {
      vibrator.vibrate(VibrationEffect.createWaveform(pattern, 0), alarmSound)
    } else {
      vibrator.vibrate(pattern, 0, alarmSound)
    }
  }

  private fun quiet() {
    handler.removeCallbacksAndMessages(null)
    voice?.shutdown()
    voice = null
    natural?.release()
    natural = null
    player?.release()
    player = null
    (getSystemService(Context.VIBRATOR_SERVICE) as Vibrator).cancel()
  }

  // ---------------------------------------------------------- the voice

  /** The natural voice if its file is ready, else the phone's own voice. */
  private fun prepareVoice(alarm: Alarm) {
    natural = alarm.spoken?.let(::open)
    if (natural != null) handler.postDelayed({ speakNaturally(alarm) }, FIRST_WORDS_AFTER)
    else preparePhoneVoice(alarm)
  }

  private fun open(name: String): MediaPlayer? {
    val player = MediaPlayer()
    return try {
      player.setAudioAttributes(alarmSound)
      // Right after a restart this folder is still locked. Then the phone's voice speaks.
      player.setDataSource(File(File(filesDir, "spoken"), name).path)
      player.prepare()
      player
    } catch (e: Exception) {
      player.release()
      null
    }
  }

  private fun speakNaturally(alarm: Alarm) {
    val file = natural ?: return
    player?.setVolume(0.15f, 0.15f)
    val again = {
      if (natural === file) {
        handler.removeCallbacksAndMessages(null)
        player?.setVolume(1f, 1f)
        handler.postDelayed({ speakNaturally(alarm) }, REPEAT_WORDS_AFTER)
      }
    }
    file.setOnCompletionListener { again() }
    file.setOnErrorListener { _, _, _ -> again(); true }
    handler.postDelayed(again, LONGEST_SPEECH)
    file.start()
  }

  private fun preparePhoneVoice(alarm: Alarm) {
    lateinit var engine: TextToSpeech
    engine = TextToSpeech(this) { status ->
      if (status != TextToSpeech.SUCCESS) return@TextToSpeech  // the ring goes on
      handler.post {
        if (voice !== engine) return@post
        engine.setAudioAttributes(alarmSound)
        engine.setSpeechRate(alarm.rate)
        val voices = runCatching { engine.voices }.getOrNull().orEmpty()
        val best = voices.find { it.name == alarm.voice }
          ?: voices.filter { it.locale.language == "en" && !it.isNetworkConnectionRequired }
            .maxByOrNull { it.quality }
        best?.let { engine.voice = it }
        engine.setOnUtteranceProgressListener(Listener { loudAgain(engine, alarm) })
        handler.postDelayed({ speak(engine, alarm) }, FIRST_WORDS_AFTER)
      }
    }
    voice = engine
  }

  private fun speak(engine: TextToSpeech, alarm: Alarm) {
    player?.setVolume(0.15f, 0.15f)
    val result = engine.speak(alarm.sentence, TextToSpeech.QUEUE_FLUSH, null, "task")
    if (result != TextToSpeech.SUCCESS) loudAgain(engine, alarm)
    // If the voice breaks and never reports back, the ring must not stay quiet.
    else handler.postDelayed({ loudAgain(engine, alarm) }, LONGEST_SPEECH)
  }

  private fun loudAgain(engine: TextToSpeech, alarm: Alarm) {
    handler.post {
      if (voice !== engine) return@post
      handler.removeCallbacksAndMessages(null)
      player?.setVolume(1f, 1f)
      handler.postDelayed({ speak(engine, alarm) }, REPEAT_WORDS_AFTER)
    }
  }

  private class Listener(val finished: () -> Unit) : UtteranceProgressListener() {
    override fun onStart(id: String?) = Unit
    override fun onDone(id: String?) = finished()
    @Deprecated("Android still calls it") override fun onError(id: String?) = finished()
  }

  // ---------------------------------------------------------- the notification

  private fun startForegroundNow(alarm: Alarm?) {
    val type = if (Build.VERSION.SDK_INT >= 34) ServiceInfo.FOREGROUND_SERVICE_TYPE_SYSTEM_EXEMPTED else 0
    ServiceCompat.startForeground(this, NOTIFICATION_ID, notification(alarm), type)
  }

  private fun screen(alarm: Alarm?) = PendingIntent.getActivity(
    this, 1, alarmScreen(this, alarm?.id),
    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)

  /** While I look at DayGoof, it goes to the alarm at once. Over other apps, Android only allows the notification. */
  private fun showIfAppIsOpen(alarm: Alarm) {
    try { screen(alarm).send() } catch (e: PendingIntent.CanceledException) { /* the notification is there */ }
  }

  private fun notification(alarm: Alarm?): Notification {
    if (Build.VERSION.SDK_INT >= 26) {
      val channel = NotificationChannel(CHANNEL, "Alarms", NotificationManager.IMPORTANCE_HIGH)
      channel.setSound(null, null)  // the service makes the sound, so it can loop
      channel.lockscreenVisibility = Notification.VISIBILITY_PUBLIC
      getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
    }
    val open = screen(alarm)
    val notification = NotificationCompat.Builder(this, CHANNEL)
      .setSmallIcon(android.R.drawable.ic_lock_idle_alarm)
      .setContentTitle(alarm?.title ?: "DayGoof")
      .setContentText("Tap to answer: Done, Snooze or Skip")
      .setCategory(NotificationCompat.CATEGORY_ALARM)
      .setPriority(NotificationCompat.PRIORITY_MAX)
      .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
      .setOngoing(true)
      .setContentIntent(open)
      .setFullScreenIntent(open, true)

    // Right after a restart the app itself can't open yet, so the ring needs its own off switch.
    if (!getSystemService(UserManager::class.java).isUserUnlocked) {
      val stop = PendingIntent.getService(
        this, 2, Intent(this, AlarmService::class.java).setAction(STOP), PendingIntent.FLAG_IMMUTABLE)
      notification.addAction(0, "Stop", stop)
    }
    return notification.build()
  }
}
