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
import com.k2fsa.sherpa.onnx.OfflineTransducerModelConfig
import java.io.File
import kotlin.math.abs

const val HEAR_RATE = 16_000

/** The two models in memory: sound to text, and text to sound. Both run only on this phone. */
class Engine(private val models: Models) {
  private val threads = (Runtime.getRuntime().availableProcessors() / 2).coerceIn(2, 4)
  private var ears: OfflineRecognizer? = null
  private var mouth: OfflineTts? = null
  private var large = false
  @Volatile var names = ""  // words that I probably say, such as my tasks: "LeetCode/gym/DBMS"
  private val hearing = Any()
  private val speaking = Any()

  /** Loading takes a moment, so it happens before the first word is needed. */
  fun warm() {
    synchronized(hearing) { ears() }
    synchronized(speaking) { mouth() }
  }

  /** Gives 400 to 900 MB of memory back. */
  fun release() {
    synchronized(hearing) { ears?.release(); ears = null }
    synchronized(speaking) { mouth?.release(); mouth = null }
  }

  private fun ears() = ears ?: models.hearing.let { model ->
    fun file(name: String) = File(models.folder(model), name).path
    large = model == LARGE
    OfflineRecognizer(null, if (large) OfflineRecognizerConfig(
      // The search follows several guesses at once. That makes it possible to prefer the names.
      decodingMethod = "modified_beam_search", hotwordsScore = 2f,
      modelConfig = OfflineModelConfig(
        transducer = OfflineTransducerModelConfig(
          encoder = file("encoder.int8.onnx"), decoder = file("decoder.int8.onnx"), joiner = file("joiner.int8.onnx")),
        modelType = "nemo_transducer", modelingUnit = "bpe", bpeVocab = file("bpe.vocab"),
        tokens = file("tokens.txt"), numThreads = threads)
    ) else OfflineRecognizerConfig(
      modelConfig = OfflineModelConfig(
        moonshine = OfflineMoonshineModelConfig(
          encoder = file("encoder_model.ort"), mergedDecoder = file("decoder_model_merged.ort")),
        tokens = file("tokens.txt"), numThreads = threads)))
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
    val stream = if (large && names.isNotEmpty()) model.createStream(names) else model.createStream()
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
