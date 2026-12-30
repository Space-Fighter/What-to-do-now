package app.daygoof.voice

import android.app.ActivityManager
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

// All are open and may be used in a paid app. Parakeet by NVIDIA: CC BY 4.0. Moonshine: MIT. Supertonic 3: OpenRAIL-M.
// Parakeet understands accents better and can be told which names to expect. Moonshine is for small phones.
val LARGE = Model("sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8", "asr-models", 482_423_982,
  "32138e576b4f074155bb3c51f3a7c242c741948b5fce2c6e670cfbf43ccd4775")
val SMALL = Model("sherpa-onnx-moonshine-base-en-quantized-2026-02-27", "asr-models", 111_266_225,
  "43232c1d13013d37317163baec3135bd771a186a4356f28c889bab453bb0e891")
val SPEAKING = Model("sherpa-onnx-supertonic-3-tts-int8-2026-05-11", "tts-models", 128_774_318,
  "82fa96f91c4ef8abaae3a14a3f4153facf88bed821d1f7331cec2700f432c427")

/** The models are too large for the app itself, so the phone fetches them once. */
class Models(context: Context) {
  private val home = File(context.noBackupFilesDir, "voice")
  private val keepSmall = File(home, "small")
  private val memory = ActivityManager.MemoryInfo()
    .also { context.getSystemService(ActivityManager::class.java).getMemoryInfo(it) }.totalMem

  /** The large ears need about 900 MB while I talk. A phone sold with 6 GB reports a little less. */
  val hearing get() = if (memory < 5_200_000_000 || keepSmall.exists()) SMALL else LARGE
  val total get() = hearing.bytes + SPEAKING.bytes
  @Volatile private var stopped = false

  fun folder(model: Model) = File(home, model.folder)
  fun ready() = folder(hearing).isDirectory && folder(SPEAKING).isDirectory

  fun remove() { home.deleteRecursively() }
  fun stop() { stopped = true }

  /** The large ears were too slow here. From now on this phone uses the small ones. */
  fun smaller(): Boolean {
    if (hearing == SMALL) return false
    val old = folder(LARGE)
    home.mkdirs()
    keepSmall.createNewFile()
    old.deleteRecursively()
    return true
  }

  /** Continues where it stopped. `tell` gets the bytes that are here, and what happens now. */
  fun fetch(tell: (Long, String) -> Unit) {
    stopped = false
    home.mkdirs()
    val room = if (hearing == LARGE) 1_300 else 700
    if (home.usableSpace < room * 1_000_000L) throw IOException("The voice needs $room MB of free space for a moment.")
    var before = 0L
    for (model in listOf(hearing, SPEAKING)) {
      if (!folder(model).isDirectory) {
        val packed = File(home, "${model.folder}.part")
        download(model, packed) { tell(before + it, "download") }
        tell(before, "unpack")
        if (hash(packed) != model.sha256) {
          packed.delete()
          throw IOException("The download was damaged. Please try again.")
        }
        unpack(packed, model) { tell(before + it, "unpack") }
        packed.delete()
      }
      before += model.bytes
      tell(before, "download")
    }
  }

  private fun download(model: Model, into: File, tell: (Long) -> Unit) = download(model.address, model.bytes, into, { stopped }, tell)

  private fun hash(file: File) = hashOf(file)

  /** Unpacks next to the final place and renames it at the end, so a half folder never counts. */
  private fun unpack(packed: File, model: Model, tell: (Long) -> Unit) {
    val half = File(home, "${model.folder}.half").apply { deleteRecursively(); mkdirs() }
    val file = packed.inputStream()
    TarArchiveInputStream(BZip2CompressorInputStream(file.buffered(1 shl 16), true)).use { tar ->
      val piece = ByteArray(1 shl 16)
      var told = 0L
      while (true) {
        val entry = tar.nextTarEntry ?: break
        if (!entry.isFile || "/test_wavs/" in entry.name) continue
        if (stopped) throw IOException("Stopped")
        File(half, File(entry.name).name).outputStream().use { out ->
          while (true) {
            val count = tar.read(piece)
            if (count < 0) break
            if (stopped) throw IOException("Stopped")
            out.write(piece, 0, count)
            val here = file.channel.position()
            if (here - told > 1_000_000) { told = here; tell(here) }
          }
        }
      }
    }
    if (!half.renameTo(folder(model))) throw IOException("The voice couldn't be saved.")
  }
}

/** Loads one file, and continues where it broke off before. */
fun download(address: String, bytes: Long, into: File, stopped: () -> Boolean, tell: (Long) -> Unit) {
  if (into.length() == bytes) return
  if (into.length() > bytes) into.delete()
  val line = URL(address).openConnection() as HttpURLConnection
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
          if (stopped()) throw IOException("Stopped")
          val count = from.read(piece)
          if (count < 0) break
          out.write(piece, 0, count)
          here += count
          if (here - told > 500_000) { told = here; tell(here) }
        }
      }
    }
    if (here != bytes) throw IOException("The download broke off.")
  } finally {
    line.disconnect()
  }
}

fun hashOf(file: File): String {
  val sum = MessageDigest.getInstance("SHA-256")
  file.inputStream().use { from ->
    val piece = ByteArray(1 shl 16)
    while (true) { val count = from.read(piece); if (count < 0) break; sum.update(piece, 0, count) }
  }
  return sum.digest().joinToString("") { "%02x".format(it) }
}

/** The AI model that understands what I write. One file. src/brain.ts says which one, and lets it think. */
class Brain(context: Context) {
  private val home = File(context.noBackupFilesDir, "brain")
  val memory = ActivityManager.MemoryInfo()
    .also { context.getSystemService(ActivityManager::class.java).getMemoryInfo(it) }.totalMem

  fun path(name: String) = File(home, name).takeIf { it.isFile }?.path
  fun remove() { home.deleteRecursively() }

  fun fetch(address: String, name: String, bytes: Long, sha256: String, tell: (Long, String) -> Unit) {
    if (path(name) != null) return
    home.mkdirs()
    val part = File(home, "$name.part")
    home.listFiles()?.filter { it != part }?.forEach { it.delete() }  // an older model
    if (home.usableSpace < bytes - part.length() + 300_000_000) throw IOException("The brain needs ${bytes / 1_000_000 + 300} MB of free space.")
    download(address, bytes, part, { false }) { tell(it, "download") }
    tell(bytes, "check")
    if (hashOf(part) != sha256) {
      part.delete()
      throw IOException("The download was damaged. Please try again.")
    }
    if (!part.renameTo(File(home, name))) throw IOException("The brain couldn't be saved.")
  }
}
