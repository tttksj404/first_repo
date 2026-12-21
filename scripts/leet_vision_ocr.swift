// macOS Vision OCR for LEET exam page images (two-column layout).
// usage: leet_vision_ocr <page.png> [--single-column]
// Prints the body lines of the left column, then the right column, top to bottom.
// Each output line is "<minX>\t<text>" where minX (0..1, relative to the column crop)
// lets the caller detect paragraph indentation.
import AppKit
import Foundation
import Vision

let args = CommandLine.arguments
guard args.count >= 2,
      let image = NSImage(contentsOfFile: args[1]),
      let cg = image.cgImage(forProposedRect: nil, context: nil, hints: nil)
else {
    FileHandle.standardError.write("usage: leet_vision_ocr <page.png> [--single-column]\n".data(using: .utf8)!)
    exit(2)
}
let singleColumn = args.contains("--single-column")
let width = CGFloat(cg.width)
let height = CGFloat(cg.height)
// Skip the running header (title, page number) and the footer.
let top = height * 0.115
let bottom = height * 0.915

func recognize(_ rect: CGRect) -> [String] {
    guard let crop = cg.cropping(to: rect) else { return [] }
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.recognitionLanguages = ["ko-KR", "en-US"]
    request.usesLanguageCorrection = true
    try? VNImageRequestHandler(cgImage: crop, options: [:]).perform([request])
    let observations = (request.results ?? []).sorted { $0.boundingBox.origin.y > $1.boundingBox.origin.y }
    return observations.compactMap { obs in
        obs.topCandidates(1).first.map { String(format: "%.3f\t", obs.boundingBox.minX) + $0.string }
    }
}

let columns: [CGRect] = singleColumn
    ? [CGRect(x: 0, y: top, width: width, height: bottom - top)]
    : [CGRect(x: 0, y: top, width: width / 2, height: bottom - top),
       CGRect(x: width / 2, y: top, width: width / 2, height: bottom - top)]
for (index, rect) in columns.enumerated() {
    print("<<COLUMN \(index)>>")
    for line in recognize(rect) { print(line) }
}
