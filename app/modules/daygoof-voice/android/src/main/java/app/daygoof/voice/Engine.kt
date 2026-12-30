package app.daygoof.voice

import android.content.Context
import com.k2fsa.sherpa.onnx.GenerationConfig
import com.k2fsa.sherpa.onnx.OfflineModelConfig
import com.k2fsa.sherpa.onnx.OfflineMoonshineModelConfig
import com.k2fsa.sherpa.onnx.OfflineRecognizer
import com.k2fsa.sherpa.onnx.OfflineRecognizerConfig
import com.k2fsa.sherpa.onnx.OfflineTts
import com.k2fsa.sherpa.onnx.OfflineTtsConfig
import com.k2fsa.sherpa.onnx.OfflineTtsModelConfig
import com.k2fsa.sherpa.onnx.OfflineTtsSupertonicModelConfig
import java.io.File
import kotlin.math.abs

const val HEAR_RATE = 16_000

/** The two models in memory: sound to text, and text to sound. Both run only on this phone. */
class Engine(private val models: Models) {
  private val threads = (Runtime.getRuntime().availableProcessors() / 2).coerceIn(2, 4)
  private var ears: OfflineRecognizer? = null
  private var mouth: OfflineTts? = null
  private val hearing = Any()
  private val speaking = Any()

  /** Loading takes a moment, so it happens before the first word is needed. */
  fun warm() {
    synchronized(hearing) { ears() }
    synchronized(speaking) { mouth() }
  }

  /** Gives about 400 MB of memory back. */
  fun release() {
    synchronized(hearing) { ears?.release(); ears = null }
    synchronized(speaking) { mouth?.release(); mouth = null }
  }

  private fun ears() = ears ?: models.folder(HEARING).let { at ->
    OfflineRecognizer(null, OfflineRecognizerConfig(
      modelConfig = OfflineModelConfig(
        moonshine = OfflineMoonshineModelConfig(
          encoder = File(at, "encoder_model.ort").path, mergedDecoder = File(at, "decoder_model_merged.ort").path),
        tokens = File(at, "tokens.txt").path, numThreads = threads)))
  }.also { ears = it }

  private fun mouth() = mouth ?: models.folder(SPEAKING).let { at ->
    fun file(name: String) = File(at, name).path
    OfflineTts(null, OfflineTtsConfig(model = OfflineTtsModelConfig(
      supertonic = OfflineTtsSupertonicModelConfig(
        durationPredictor = file("duration_predictor.int8.onnx"), textEncoder = file("text_encoder.int8.onnx"),
        vectorEstimator = file("vector_estimator.int8.onnx"), vocoder = file("vocoder.int8.onnx"),
        ttsJson = file("tts.json"), unicodeIndexer = file("unicode_indexer.bin"), voiceStyle = file("voice.bin")),
      numThreads = threads)))
  }.also { mouth = it }

  fun hear(sound: FloatArray): String = synchronized(hearing) {
    val model = ears()
    val stream = model.createStream()
    try {
      stream.acceptWaveform(sound, HEAR_RATE)
      model.decode(stream)
      model.getResult(stream).text.trim()
    } finally {
      stream.release()
    }
  }

  class Sound(val samples: FloatArray, val rate: Int)

  fun speak(text: String, voice: Int, speed: Float): Sound = synchronized(speaking) {
    // 5 rounds sound natural. With 3, words went wrong in our test.
    val made = mouth().generateWithConfig(text, GenerationConfig(
      sid = voice, speed = 1.05f * speed, numSteps = 5, extra = mapOf("lang" to "en")))
    Sound(trim(made.samples, made.sampleRate), made.sampleRate)
  }

  /** The model puts almost a second of silence around each sentence. That would sound choppy. */
  private fun trim(all: FloatArray, rate: Int): FloatArray {
    val first = all.indexOfFirst { abs(it) > 0.008f }
    if (first < 0) return all
    val last = all.indexOfLast { abs(it) > 0.008f }
    return all.copyOfRange(maxOf(0, first - rate / 50), minOf(all.size, last + rate * 14 / 100))
  }
}
