package app.daygoof.voice

import android.content.Context
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.AtomicFile
import android.util.Log
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.concurrent.thread

private const val KEEP_WARM = 120_000L

/** The bridge: these are the functions that TypeScript can call. */
class DayGoofVoiceModule : Module() {
  private val context: Context
    get() = requireNotNull(appContext.reactContext) { "The app is closing" }
  private val models by lazy { Models(context) }
  private val engine by lazy { Engine(models) }
  private val open = mutableSetOf<String>()  // sentences that aren't finished
  private val mouth by lazy { Mouth(engine, { ears.open }) { id -> synchronized(open) { open.remove(id) }; sendEvent("said", mapOf("id" to id)); rest() } }
  private val ears: Ears by lazy {
    Ears(context, engine, { synchronized(open) { open.isNotEmpty() } }) { event, text -> sendEvent("ears", mapOf("event" to event, "text" to text)) }
  }
  private val main = Handler(Looper.getMainLooper())
  @Volatile private var fetching = false
  private val brain by lazy { Brain(context) }
  @Volatile private var growing = false

  /** The models leave the memory two minutes after the last word. */
  private fun rest() {
    main.removeCallbacksAndMessages(null)
    main.postDelayed({ if (!ears.open) thread { engine.release() } }, KEEP_WARM)
  }

  override fun definition() = ModuleDefinition {
    Name("DayGoofVoice")
    Events("said", "ears", "fetched", "brain")

    Function("ready") { models.ready() }
    Function("size") { models.total.toDouble() }

    /** Fetches the models, or joins a download that is already running. */
    Function("fetch") {
      if (!fetching) {
        fetching = true
        thread(name = "voice-fetch") {
          android.os.Process.setThreadPriority(5)  // Unpacking is heavy. The screen goes first.
          val problem = runCatching { models.fetch { bytes, step -> sendEvent("fetched", mapOf("bytes" to bytes.toDouble(), "step" to step)) } }
            .exceptionOrNull()
          fetching = false
          sendEvent("fetched", mapOf("bytes" to 0.0, "step" to if (problem == null) "ready" else "failed", "why" to (problem?.message ?: "")))
        }
      }
    }
    Function("memory") { brain.memory.toDouble() }
    Function("brainPath") { name: String -> brain.path(name) }
    AsyncFunction("removeBrain") { -> brain.remove() }
    Function("fetchBrain") { address: String, name: String, bytes: Double, sha256: String ->
      if (!growing) {
        growing = true
        thread(name = "brain-fetch") {
          val problem = runCatching {
            brain.fetch(address, name, bytes.toLong(), sha256) { here, step -> sendEvent("brain", mapOf("bytes" to here.toDouble(), "step" to step)) }
          }.exceptionOrNull()
          growing = false
          sendEvent("brain", mapOf("bytes" to 0.0, "step" to if (problem == null) "ready" else "failed", "why" to (problem?.message ?: "")))
        }
      }
    }
    /** False means: these already are the small ears. */
    AsyncFunction("smaller") { -> engine.release(); models.smaller() }
    Function("stopFetch") { models.stop() }
    AsyncFunction("remove") { -> ears.stop(); mouth.hush(); engine.release(); models.remove() }

    AsyncFunction("warm") { -> if (models.ready()) { engine.warm(); rest() } }
    /** The microphone opens at once. The models load while I begin to speak. */
    AsyncFunction("listen") { names: String -> engine.names = names; ears.start(); thread { runCatching { engine.warm() } }; Unit }
    AsyncFunction("stopListening") { -> ears.stop(); rest() }

    Function("speak") { id: String, text: String, voice: Int, speed: Float ->
      synchronized(open) { open.add(id) }
      mouth.speak(id, text, voice, speed)
    }
    Function("hush") { mouth.hush() }
    Function("duck") { on: Boolean -> mouth.duck(on) }

    /** Speaks a sentence into a file, for an alarm that rings later. */
    AsyncFunction("record") { name: String, text: String, voice: Int, speed: Float ->
      val file = File(File(context.filesDir, "spoken").apply { mkdirs() }, name)
      if (!file.exists()) { save(file, engine.speak(text, voice, speed)); rest() }
      file.path
    }
    AsyncFunction("keepRecords") { names: List<String> ->
      File(context.filesDir, "spoken").listFiles()
        // A day longer, because I may have pressed Snooze.
        ?.filter { it.name !in names && System.currentTimeMillis() - it.lastModified() > 86_400_000 }?.forEach { it.delete() }
      Unit
    }

    /** Is this phone fast enough? Speaks a sentence without a sound and listens to it. */
    AsyncFunction("check") { ->
      engine.warm()
      val from = SystemClock.elapsedRealtime()
      val sound = engine.speak("Move my meeting to four thirty, please.", 0, 1f)
      val spoken = SystemClock.elapsedRealtime()
      val heard = ears.rehearse(slower(sound))
      val done = SystemClock.elapsedRealtime()
      rest()
      Log.i("DayGoofVoice", "check: ${spoken - from} ms to speak, ${done - spoken} ms to hear '$heard'")
      mapOf("seconds" to sound.samples.size.toDouble() / sound.rate, "speakMs" to (spoken - from).toDouble(),
        "hearMs" to (done - spoken).toDouble(), "heard" to heard)
    }

    OnActivityEntersBackground { ears.stop(); mouth.hush() }
    OnDestroy { ears.stop(); mouth.hush(); engine.release() }
  }

  /** 44,100 numbers a second become 16,000. */
  private fun slower(sound: Engine.Sound): FloatArray {
    val step = sound.rate.toDouble() / HEAR_RATE
    return FloatArray((sound.samples.size / step).toInt()) { i ->
      val from = (i * step).toInt()
      val to = minOf(sound.samples.size, ((i + 1) * step).toInt()).coerceAtLeast(from + 1)
      var sum = 0f
      for (k in from until to) sum += sound.samples[k]
      sum / (to - from)
    }
  }

  private fun save(file: File, sound: Engine.Sound) {
    val bytes = sound.samples.size * 2
    val out = ByteBuffer.allocate(44 + bytes).order(ByteOrder.LITTLE_ENDIAN)
    out.put("RIFF".toByteArray()).putInt(36 + bytes).put("WAVEfmt ".toByteArray()).putInt(16)
    out.putShort(1).putShort(1).putInt(sound.rate).putInt(sound.rate * 2).putShort(2).putShort(16)
    out.put("data".toByteArray()).putInt(bytes)
    sound.samples.forEach { out.putShort((it.coerceIn(-1f, 1f) * 32767).toInt().toShort()) }
    val safe = AtomicFile(file)
    val stream = safe.startWrite()
    stream.write(out.array())
    safe.finishWrite(stream)
  }
}
