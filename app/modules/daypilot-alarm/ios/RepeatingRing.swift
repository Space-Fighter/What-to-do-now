import AVFoundation
import UserNotifications

/// Older iPhones give apps no alarms. So we line up long ringing sounds, one after another,
/// with the spoken task between them. They stop when I answer, or after about 90 seconds.
/// The silent switch mutes them: Apple allows no way around that here.
final class RepeatingRing: AlarmClock {
  private let center = UNUserNotificationCenter.current()
  // An iPhone keeps at most 64 waiting notifications, and each alarm needs 5.
  private let mostAlarms = 12

  func askPermission() async -> Bool {
    (try? await center.requestAuthorization(options: [.alert, .sound])) ?? false
  }

  func setAll(_ alarms: [AlarmRecord]) async throws {
    let waiting = await center.pendingNotificationRequests().map(\.identifier)
    // If an alarm's first sound (number 0) has played, it is ringing now: leave the rest alone.
    let old = waiting.filter { name in
      name.hasPrefix("plan/") && waiting.contains(String(name.dropLast()) + "0")
    }
    center.removePendingNotificationRequests(withIdentifiers: old)
    let snoozed = Set(waiting.filter { $0.hasPrefix("snooze/") }.map { $0.split(separator: "/")[1] })

    let next = alarms
      .compactMap { alarm in alarm.date.map { (alarm, $0) } }
      .filter { $0.1 > Date() && !snoozed.contains(Substring($0.0.id)) }
      .sorted { $0.1 < $1.1 }
      .prefix(max(0, mostAlarms - snoozed.count))
    for (alarm, date) in next { try await set("plan", alarm, at: date) }
  }

  func snooze(_ alarm: AlarmRecord, until: Date) async throws {
    try await set("snooze", alarm, at: until)
  }

  func stopRinging(_ id: String) async {
    let waiting = await center.pendingNotificationRequests().map(\.identifier)
    let shown = await center.deliveredNotifications().map(\.request.identifier)
    let mine = (waiting + shown).filter { $0.contains("/\(id)/") }
    center.removePendingNotificationRequests(withIdentifiers: mine)
    center.removeDeliveredNotifications(withIdentifiers: mine)
  }

  private func set(_ kind: String, _ alarm: AlarmRecord, at date: Date) async throws {
    // Apple gives apps no access to the phone's own alarm sound, so "phone" means our ring here.
    let name = alarm.sound == "phone" ? "daypilot_ring" : alarm.sound
    let ring = "\(name).wav", shortRing = "\(name)_short.wav"
    let words = await spoken(alarm) ?? shortRing
    let sounds: [(after: Double, file: String)] =
      [(0, shortRing), (9, words), (20, ring), (50, words), (61, ring)]

    for (n, sound) in sounds.enumerated() {
      let content = UNMutableNotificationContent()
      content.title = alarm.title
      content.body = "Tap to answer: Done, Snooze or Skip"
      content.sound = UNNotificationSound(named: UNNotificationSoundName(sound.file))
      content.interruptionLevel = .timeSensitive
      content.threadIdentifier = alarm.id
      content.userInfo = ["url": "daypilot:///alarm?id=\(alarm.id)"]

      let parts = Calendar.current.dateComponents(
        [.year, .month, .day, .hour, .minute, .second],
        from: date.addingTimeInterval(sound.after))
      try await center.add(UNNotificationRequest(
        identifier: "\(kind)/\(alarm.id)/\(n)",
        content: content,
        trigger: UNCalendarNotificationTrigger(dateMatching: parts, repeats: false)))
    }
  }

  // MARK: the voice

  private var speakers: [AVSpeechSynthesizer] = []

  /// Records the sentence into a sound file that a notification can play.
  private func spoken(_ alarm: AlarmRecord) async -> String? {
    let name = "task-\(alarm.id).caf"
    guard let library = FileManager.default.urls(for: .libraryDirectory, in: .userDomainMask).first
    else { return nil }
    let folder = library.appendingPathComponent("Sounds")
    try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    let url = folder.appendingPathComponent(name)

    let words = AVSpeechUtterance(string: alarm.sentence)
    words.voice = alarm.voice.flatMap { AVSpeechSynthesisVoice(identifier: $0) }
      ?? AVSpeechSynthesisVoice(language: "en-US")
    words.rate = AVSpeechUtteranceDefaultSpeechRate * Float(alarm.rate)

    let speaker = AVSpeechSynthesizer()
    speakers.append(speaker)  // it must stay alive until the recording is finished
    defer { speakers.removeAll { $0 === speaker } }

    return await withCheckedContinuation { finish in
      var file: AVAudioFile?
      var answered = false
      speaker.write(words) { buffer in
        guard !answered, let sound = buffer as? AVAudioPCMBuffer else { return }
        if sound.frameLength == 0 {  // an empty piece means: that was all
          answered = true
          finish.resume(returning: file == nil ? nil : name)
          return
        }
        do {
          if file == nil {
            // Plain 16-bit sound, which notifications can play.
            let plain: [String: Any] = [
              AVFormatIDKey: kAudioFormatLinearPCM, AVLinearPCMBitDepthKey: 16,
              AVLinearPCMIsFloatKey: false,
              AVSampleRateKey: sound.format.sampleRate,
              AVNumberOfChannelsKey: sound.format.channelCount]
            file = try AVAudioFile(
              forWriting: url, settings: plain,
              commonFormat: sound.format.commonFormat, interleaved: sound.format.isInterleaved)
          }
          try file?.write(from: sound)
        } catch {
          answered = true
          finish.resume(returning: nil)
        }
      }
    }
  }
}
