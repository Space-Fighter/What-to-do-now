package app.daygoof.voice

import android.annotation.SuppressLint
import android.content.Context
import android.media.AudioDeviceInfo
import android.media.AudioFormat
import android.media.AudioManager
import android.media.AudioRecord
import android.media.MediaRecorder
import android.media.audiofx.AcousticEchoCanceler
import android.media.audiofx.NoiseSuppressor
import android.os.Build
import android.util.Log
import com.k2fsa.sherpa.onnx.SileroVadModelConfig
import com.k2fsa.sherpa.onnx.Vad
import com.k2fsa.sherpa.onnx.VadModelConfig
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.Future
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import kotlin.concurrent.thread

private const val PIECE = 512  // what the speech finder wants: 32 ms

/** Keeps the microphone open for a whole conversation. The sound stays on the phone and is thrown away. */
class Ears(
  private val context: Context,
  private val engine: Engine,
  private val overVoice: () -> Boolean,
  private val tell: (event: String, text: String) -> Unit,
) {
  @Volatile private var on = false
  private var work: Thread? = null
  private val understand = Executors.newSingleThreadExecutor()
  private val busy = AtomicBoolean(false)
  private val audio = context.getSystemService(AudioManager::class.java)

  val open get() = on

  @Synchronized fun start() {
    if (on) return
    on = true
    work = thread(name = "voice-ears", priority = Thread.MAX_PRIORITY) {
      try { listen() } catch (e: Exception) {
        Log.e("DayGoofVoice", "stopped listening", e)
        if (on) tell("problem", "I can’t use the microphone now.")
      } finally { on = false; tell("closed", "") }
    }
  }

  @Synchronized fun stop() {
    if (!on) return
    on = false
    work?.join(1_500)
    work = null
  }

  @SuppressLint("MissingPermission")  // the app asks before it calls start()
  private fun listen() {
    val finder = finder()
    val before = audio.mode
    callMode(true)
    val size = maxOf(HEAR_RATE, AudioRecord.getMinBufferSize(HEAR_RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT))
    val mic = AudioRecord(MediaRecorder.AudioSource.VOICE_COMMUNICATION, HEAR_RATE,
      AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT, size)
    val helpers = listOfNotNull(
      if (AcousticEchoCanceler.isAvailable()) runCatching { AcousticEchoCanceler.create(mic.audioSessionId) }.getOrNull() else null,
      if (NoiseSuppressor.isAvailable()) runCatching { NoiseSuppressor.create(mic.audioSessionId) }.getOrNull() else null)
    helpers.forEach { runCatching { it.enabled = true } }
    try {
      mic.startRecording()
      follow(finder, tell) { piece ->
        var at = 0
        while (at < PIECE) {
          val count = mic.read(piece, at, PIECE - at)
          if (count <= 0) throw IllegalStateException("microphone error $count")
          at += count
        }
        on
      }
    } finally {
      helpers.forEach { it.release() }
      runCatching { mic.stop() }
      mic.release()
      finder.release()
      callMode(false, before)
    }
  }

  private fun finder() = Vad(context.assets, VadModelConfig(
    sileroVadModelConfig = SileroVadModelConfig(model = "voice/silero_vad.onnx", windowSize = PIECE),
    sampleRate = HEAR_RATE, numThreads = 1))

  /** Goes the whole way without a microphone: is somebody speaking, when does it end, which words? */
  fun rehearse(sound: FloatArray): String {
    val finder = finder()
    val all = sound + FloatArray(HEAR_RATE)  // a second of silence ends the turn
    var at = 0
    var heard = ""
    val done = CountDownLatch(1)
    follow(finder, { event, text -> if (event == "heard") { heard = text; done.countDown() } }) { piece ->
      if (at + PIECE > all.size) false
      else { for (i in 0 until PIECE) piece[i] = (all[at + i].coerceIn(-1f, 1f) * 32767).toInt().toShort(); at += PIECE; true }
    }
    done.await(30, TimeUnit.SECONDS)
    finder.release()
    return heard
  }

  /** The sound comes piece by piece. The words go out as "began", "words", "heard" and "nothing". */
  private fun follow(finder: Vad, tell: (String, String) -> Unit, read: (ShortArray) -> Boolean) {
    val turn = Turn()
    val piece = ShortArray(PIECE)
    val sound = Sound()
    var early: Pair<Int, Future<String>>? = null
    while (read(piece)) {
      val floats = FloatArray(PIECE) { piece[it] / 32768f }
      sound.add(floats, turn.talking)
      when (turn.next(finder.compute(floats), overVoice())) {
        Step.NOTHING -> Unit
        Step.BEGAN -> { early = null; tell("began", "") }
        Step.PEEK -> if (busy.compareAndSet(false, true)) {
          val now = sound.all()
          understand.execute {
            try { engine.hear(now).let { if (it.isNotEmpty()) tell("words", it) } }
            catch (e: Exception) { Log.w("DayGoofVoice", "no words", e) }
            finally { busy.set(false) }
          }
        }
        Step.ASK -> { val now = sound.all(); early = sound.size to understand.submit<String> { engine.hear(now) } }
        Step.DROPPED -> { sound.clear(); tell("nothing", "") }
        Step.ENDED -> {
          // The words were already looked for during the silence. If I went on speaking, once more.
          val quiet = (Turn.END - Turn.EARLY + 32) * HEAR_RATE / 1000
          val ready = early?.takeIf { sound.size - it.first <= quiet }?.second
          val now = sound.all()
          sound.clear()
          understand.execute {
            val text = runCatching { ready?.get() ?: engine.hear(now) }.getOrDefault("")
            if (text.any { it.isLetterOrDigit() }) tell("heard", text) else tell("nothing", "")
          }
        }
      }
    }
  }

  /** The sound of one turn, with a little from before it, or the first letter is missing. */
  private class Sound {
    private val pieces = ArrayDeque<FloatArray>()
    val size get() = pieces.size * PIECE
    fun add(piece: FloatArray, keep: Boolean) {
      pieces.addLast(piece)
      if (!keep) while (pieces.size > 16) pieces.removeFirst()  // half a second
    }
    fun all() = FloatArray(size).also { out -> pieces.forEachIndexed { i, p -> p.copyInto(out, i * PIECE) } }
    fun clear() = pieces.clear()
  }

  /** As in a phone call with the loudspeaker on, or with headphones if they are there. */
  @Suppress("DEPRECATION")
  private fun callMode(start: Boolean, before: Int = AudioManager.MODE_NORMAL) {
    runCatching {
      if (!start) {
        if (Build.VERSION.SDK_INT >= 31) audio.clearCommunicationDevice() else audio.isSpeakerphoneOn = false
        audio.mode = before
        return
      }
      audio.mode = AudioManager.MODE_IN_COMMUNICATION
      if (Build.VERSION.SDK_INT >= 31) {
        val all = audio.availableCommunicationDevices
        val best = HEADPHONES.firstNotNullOfOrNull { type -> all.find { it.type == type } }
          ?: all.find { it.type == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER }
        best?.let(audio::setCommunicationDevice)
      } else {
        audio.isSpeakerphoneOn = !audio.isWiredHeadsetOn && !audio.isBluetoothA2dpOn
      }
    }.onFailure { Log.w("DayGoofVoice", "call mode", it) }
  }

  private companion object {
    val HEADPHONES = listOf(AudioDeviceInfo.TYPE_WIRED_HEADSET, AudioDeviceInfo.TYPE_WIRED_HEADPHONES,
      AudioDeviceInfo.TYPE_USB_HEADSET, 26 /* TYPE_BLE_HEADSET */, AudioDeviceInfo.TYPE_BLUETOOTH_SCO)
  }
}
