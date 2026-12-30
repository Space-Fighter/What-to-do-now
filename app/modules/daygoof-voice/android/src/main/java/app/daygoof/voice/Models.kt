package app.daygoof.voice

import android.content.Context
import org.apache.commons.compress.archivers.tar.TarArchiveInputStream
import org.apache.commons.compress.compressors.bzip2.BZip2CompressorInputStream
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

private const val RELEASES = "https://github.com/k2-fsa/sherpa-onnx/releases/download"

/** One model: a packed file in the internet, and a folder on the phone. */
class Model(val folder: String, private val group: String, val bytes: Long, val sha256: String) {
  val address get() = "$RELEASES/$group/$folder.tar.bz2"
}

// Both are open and may be used in a paid app. Moonshine (English): MIT. Supertonic 3: OpenRAIL-M.
val HEARING = Model("sherpa-onnx-moonshine-base-en-quantized-2026-02-27", "asr-models", 111_266_225,
  "43232c1d13013d37317163baec3135bd771a186a4356f28c889bab453bb0e891")
val SPEAKING = Model("sherpa-onnx-supertonic-3-tts-int8-2026-05-11", "tts-models", 128_774_318,
  "82fa96f91c4ef8abaae3a14a3f4153facf88bed821d1f7331cec2700f432c427")

/** The models are too large for the app itself, so the phone fetches them once. */
class Models(context: Context) {
  private val home = File(context.noBackupFilesDir, "voice")
  val total = HEARING.bytes + SPEAKING.bytes
  @Volatile private var stopped = false

  fun folder(model: Model) = File(home, model.folder)
  fun ready() = folder(HEARING).isDirectory && folder(SPEAKING).isDirectory

  fun remove() { home.deleteRecursively() }
  fun stop() { stopped = true }

  /** Continues where it stopped. `tell` gets the bytes that are here, and what happens now. */
  fun fetch(tell: (Long, String) -> Unit) {
    stopped = false
    home.mkdirs()
    if (home.usableSpace < 700_000_000) throw IOException("The voice needs 700 MB of free space for a moment.")
    var before = 0L
    for (model in listOf(HEARING, SPEAKING)) {
      if (!folder(model).isDirectory) {
        val packed = File(home, "${model.folder}.part")
        download(model, packed) { tell(before + it, "download") }
        tell(before + model.bytes, "unpack")
        if (hash(packed) != model.sha256) {
          packed.delete()
          throw IOException("The download was damaged. Please try again.")
        }
        unpack(packed, model)
        packed.delete()
      }
      before += model.bytes
      tell(before, "download")
    }
  }

  private fun download(model: Model, into: File, tell: (Long) -> Unit) {
    if (into.length() == model.bytes) return
    if (into.length() > model.bytes) into.delete()
    val line = URL(model.address).openConnection() as HttpURLConnection
    line.connectTimeout = 20_000
    line.readTimeout = 30_000
    if (into.length() > 0) line.setRequestProperty("Range", "bytes=${into.length()}-")
    try {
      val more = line.responseCode == 206  // 200 means: from the beginning again
      if (!more && line.responseCode != 200) throw IOException("The download server said ${line.responseCode}.")
      var here = if (more) into.length() else 0L
      var told = 0L
      FileOutputStream(into, more).use { out ->
        line.inputStream.use { from ->
          val piece = ByteArray(1 shl 16)
          while (true) {
            if (stopped) throw IOException("Stopped")
            val count = from.read(piece)
            if (count < 0) break
            out.write(piece, 0, count)
            here += count
            if (here - told > 500_000) { told = here; tell(here) }
          }
        }
      }
      if (here != model.bytes) throw IOException("The download broke off.")
    } finally {
      line.disconnect()
    }
  }

  private fun hash(file: File): String {
    val sum = MessageDigest.getInstance("SHA-256")
    file.inputStream().use { from ->
      val piece = ByteArray(1 shl 16)
      while (true) { val count = from.read(piece); if (count < 0) break; sum.update(piece, 0, count) }
    }
    return sum.digest().joinToString("") { "%02x".format(it) }
  }

  /** Unpacks next to the final place and renames it at the end, so a half folder never counts. */
  private fun unpack(packed: File, model: Model) {
    val half = File(home, "${model.folder}.half").apply { deleteRecursively(); mkdirs() }
    TarArchiveInputStream(BZip2CompressorInputStream(packed.inputStream().buffered(1 shl 16), true)).use { tar ->
      while (true) {
        val entry = tar.nextTarEntry ?: break
        if (!entry.isFile || "/test_wavs/" in entry.name) continue
        if (stopped) throw IOException("Stopped")
        File(half, File(entry.name).name).outputStream().use { tar.copyTo(it, 1 shl 16) }
      }
    }
    if (!half.renameTo(folder(model))) throw IOException("The voice couldn't be saved.")
  }
}
