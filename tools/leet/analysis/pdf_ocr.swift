import Foundation
import PDFKit
import Vision
let a = CommandLine.arguments; let d = PDFDocument(url: URL(fileURLWithPath: a[1]))!; var out = ""
for i in 0..<d.pageCount { autoreleasepool {
  let p = d.page(at: i)!; let r = p.bounds(for: .mediaBox); let s = 2400.0 / max(r.width, r.height)
  guard let im = p.thumbnail(of: NSSize(width: r.width*s, height: r.height*s), for: .mediaBox).cgImage(forProposedRect: nil, context: nil, hints: nil) else { return }
  let q = VNRecognizeTextRequest(); q.recognitionLevel = .accurate; q.recognitionLanguages = ["ko-KR","en-US"]; q.usesLanguageCorrection = true
  try? VNImageRequestHandler(cgImage: im, options: [:]).perform([q])
  for o in q.results ?? [] { let y = o.boundingBox.midY; if y > 0.05 && y < 0.95, let t = o.topCandidates(1).first { out += t.string + "\n" } }
} }
try! out.write(toFile: a[2], atomically: true, encoding: .utf8)
