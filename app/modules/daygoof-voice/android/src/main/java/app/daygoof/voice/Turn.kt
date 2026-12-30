package app.daygoof.voice

/** What the ears should do after a piece of sound. */
enum class Step { NOTHING, BEGAN, PEEK, ASK, DROPPED, ENDED }

/**
 * Finds the beginning and the end of what I say, from one number for each 32 ms:
 * how likely it is that somebody speaks. No Android in here, so it can be tested alone.
 */
class Turn(private val pieceMs: Int = 32) {
  private var loudFor = 0
  private var quietFor = 0
  private var length = 0
  private var peeked = 0
  private var asked = false
  var talking = false
    private set

  /** `overVoice`: DayGoof itself speaks now, so more is needed before it counts as me. */
  fun next(chance: Float, overVoice: Boolean): Step {
    val loud = chance > if (talking) 0.35f else if (overVoice) 0.75f else 0.5f
    if (!talking) {
      loudFor = if (loud) loudFor + pieceMs else 0
      if (loudFor < if (overVoice) 250 else 96) return Step.NOTHING
      talking = true
      length = loudFor; quietFor = 0; peeked = 0; asked = false
      return Step.BEGAN
    }
    length += pieceMs
    quietFor = if (loud) 0 else quietFor + pieceMs
    if (loud && asked) asked = false  // only a short breath: what was understood so far is thrown away
    if (length - quietFor < 200 && quietFor > 300) return end(Step.DROPPED)  // a click or a cough
    if (quietFor >= END || length >= LONGEST) return end(Step.ENDED)
    if (quietFor >= EARLY && !asked) { asked = true; return Step.ASK }
    if (loud && length - peeked >= PEEK) { peeked = length; return Step.PEEK }
    return Step.NOTHING
  }

  private fun end(step: Step): Step { talking = false; loudFor = 0; return step }

  companion object {
    const val EARLY = 320      // begins to understand while it still waits for more
    const val END = 640
    const val PEEK = 900       // shows the words so far
    const val LONGEST = 25_000
  }
}
