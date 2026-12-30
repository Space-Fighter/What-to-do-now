package app.daygoof.eyes

import android.net.Uri
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import expo.modules.kotlin.Promise
import expo.modules.kotlin.exception.CodedException
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition

/** Reads the words in a photo, on the phone itself. Nothing is sent. */
class DayGoofEyesModule : Module() {
  override fun definition() = ModuleDefinition {
    Name("DayGoofEyes")

    AsyncFunction("read") { uri: String, promise: Promise ->
      val context = requireNotNull(appContext.reactContext) { "The app is closing" }
      val image = InputImage.fromFilePath(context, Uri.parse(uri))
      val reader = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
      reader.process(image)
        .addOnSuccessListener { found ->
          val lines = found.textBlocks.flatMap { it.lines }
          promise.resolve(lines.flatMapIndexed { number, line ->
            line.elements.mapNotNull { word ->
              word.boundingBox?.let {
                mapOf("text" to word.text, "line" to number, "x" to it.left.toDouble(), "y" to it.top.toDouble(),
                  "width" to it.width().toDouble(), "height" to it.height().toDouble())
              }
            }
          })
        }
        .addOnFailureListener { promise.reject(CodedException("ERR_READ", "This picture can’t be read.", it)) }
        .addOnCompleteListener { reader.close() }
    }
  }
}
