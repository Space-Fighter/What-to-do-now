import ExpoModulesCore
import ImageIO
import Vision

/// Reads the words in a photo, on the phone itself. Nothing is sent.
public class DayGoofEyesModule: Module {
  public func definition() -> ModuleDefinition {
    Name("DayGoofEyes")

    AsyncFunction("read") { (url: URL) -> [[String: Any]] in
      guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
            let picture = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        throw Exception(name: "ERR_READ", description: "This picture can’t be read.")
      }
      let request = VNRecognizeTextRequest()
      request.recognitionLevel = .accurate
      try VNImageRequestHandler(cgImage: picture).perform([request])
      let width = Double(picture.width), height = Double(picture.height)
      var words: [[String: Any]] = []
      for (number, line) in (request.results ?? []).enumerated() {
        guard let best = line.topCandidates(1).first else { continue }
        for part in best.string.split(separator: " ") {
          // Vision measures from the lower left corner, in parts of the picture.
          guard let box = try? best.boundingBox(for: part.startIndex..<part.endIndex)?.boundingBox else { continue }
          words.append(["text": String(part), "line": number, "x": box.minX * width, "y": (1 - box.maxY) * height,
                        "width": box.width * width, "height": box.height * height])
        }
      }
      return words
    }
  }
}
