import AlarmKit
import AppIntents
import SwiftUI

/// iOS 26 and newer: Apple's own alarms. They ring until I stop them, also in silent mode.
@available(iOS 26.0, *)
final class AppleAlarmClock: AlarmClock {
  private struct NoExtras: AlarmMetadata {}
  private let storage = UserDefaults.standard
  private let key = "daypilot.alarms"  // alarm id -> block id, for the planned alarms
  private let snoozedKey = "daypilot.snoozed"

  func askPermission() async -> Bool {
    (try? await AlarmManager.shared.requestAuthorization()) == .authorized
  }

  func setAll(_ alarms: [AlarmRecord]) async throws {
    // An alarm that is ringing right now stays, until I answer it.
    let ringing = Set(((try? AlarmManager.shared.alarms) ?? [])
      .filter { $0.state == .alerting }.map(\.id.uuidString))
    var planned = saved(key).filter { ringing.contains($0.key) }
    for id in saved(key).keys where !ringing.contains(id) { cancel(id) }
    let snoozed = Set(saved(snoozedKey).values)
    for alarm in alarms where !snoozed.contains(alarm.id) {
      guard let date = alarm.date, date > Date() else { continue }
      let id = UUID()
      try await set(id, alarm, at: date)
      planned[id.uuidString] = alarm.id
      storage.set(planned, forKey: key)
    }
    storage.set(planned, forKey: key)
  }

  func snooze(_ alarm: AlarmRecord, until: Date) async throws {
    let id = UUID()
    try await set(id, alarm, at: until)
    var snoozed = saved(snoozedKey)
    snoozed[id.uuidString] = alarm.id
    storage.set(snoozed, forKey: snoozedKey)
  }

  func stopRinging(_ blockId: String) async {
    for list in [key, snoozedKey] {
      var all = saved(list)
      for (id, block) in all where block == blockId {
        if let uuid = UUID(uuidString: id) { try? AlarmManager.shared.stop(id: uuid) }
        cancel(id)
        all[id] = nil
      }
      storage.set(all, forKey: list)
    }
  }

  private func set(_ id: UUID, _ alarm: AlarmRecord, at date: Date) async throws {
    let answer = AlarmButton(text: "Answer", textColor: .white, systemImageName: "checkmark.circle")
    let open = AlarmButton(text: "Open", textColor: .white, systemImageName: "arrow.up.right.circle")
    let alert = AlarmPresentation.Alert(
      title: LocalizedStringResource(stringLiteral: alarm.title),
      stopButton: answer,
      secondaryButton: open,
      secondaryButtonBehavior: .custom)

    let look = AlarmAttributes<NoExtras>(
      presentation: AlarmPresentation(alert: alert),
      metadata: NoExtras(),
      tintColor: .green)

    // Both buttons open DayPilot, which then speaks and shows Done, Snooze and Skip.
    _ = try await AlarmManager.shared.schedule(
      id: id,
      configuration: AlarmManager.AlarmConfiguration<NoExtras>(
        schedule: .fixed(date),
        attributes: look,
        stopIntent: OpenAlarm(blockId: alarm.id),
        secondaryIntent: OpenAlarm(blockId: alarm.id),
        sound: alarm.sound == "phone" ? .default : .named("\(alarm.sound).wav")))
  }

  private func cancel(_ id: String) {
    if let uuid = UUID(uuidString: id) { try? AlarmManager.shared.cancel(id: uuid) }
  }

  private func saved(_ list: String) -> [String: String] {
    storage.dictionary(forKey: list) as? [String: String] ?? [:]
  }
}

@available(iOS 26.0, *)
struct OpenAlarm: LiveActivityIntent {
  static var title: LocalizedStringResource = "Answer the alarm"
  static var openAppWhenRun = true

  @Parameter(title: "Task") var blockId: String

  init() {}
  init(blockId: String) { self.blockId = blockId }

  func perform() async throws -> some IntentResult {
    UserDefaults.standard.set(blockId, forKey: openedKey)
    return .result()
  }
}
