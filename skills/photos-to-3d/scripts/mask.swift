import Foundation
import Vision
import CoreImage
import ImageIO
import UniformTypeIdentifiers
// mask <photosDir> <outDir> : foreground mask per photo (white = object), choosing the subject that is large and near the centre.
// Photos where Vision finds nothing are listed at the end: draw or colour-key those by hand.
let a = CommandLine.arguments
let ctx = CIContext(), fm = FileManager.default
try fm.createDirectory(atPath: a[2], withIntermediateDirectories: true)
let files = try fm.contentsOfDirectory(at: URL(fileURLWithPath: a[1]), includingPropertiesForKeys: nil)
  .filter { ["JPG", "JPEG", "PNG", "HEIC"].contains($0.pathExtension.uppercased()) }.sorted { $0.lastPathComponent < $1.lastPathComponent }
var none: [String] = []
for f in files { autoreleasepool {
  let name = f.deletingPathExtension().lastPathComponent
  guard let ci = CIImage(contentsOf: f) else { none.append(name); return }
  let h = VNImageRequestHandler(ciImage: ci, options: [:]), rq = VNGenerateForegroundInstanceMaskRequest()
  do {
    try h.perform([rq])
    guard let o = rq.results?.first else { none.append(name); return }
    let pb = o.instanceMask; CVPixelBufferLockBaseAddress(pb, .readOnly)
    let w = CVPixelBufferGetWidth(pb), ht = CVPixelBufferGetHeight(pb), bpr = CVPixelBufferGetBytesPerRow(pb)
    let base = CVPixelBufferGetBaseAddress(pb)!.assumingMemoryBound(to: UInt8.self)
    var score = [Int: Double](), area = [Int: Int]()
    for y in 0..<ht { for x in 0..<w { let v = Int(base[y*bpr+x]); if v == 0 { continue }
      let dx = Double(x)/Double(w)-0.5, dy = Double(y)/Double(ht)-0.5
      score[v, default: 0] += exp(-(dx*dx+dy*dy)*8); area[v, default: 0] += 1 } }
    CVPixelBufferUnlockBaseAddress(pb, .readOnly)
    guard let best = score.max(by: { $0.value < $1.value })?.key else { none.append(name); return }
    let mi = CIImage(cvPixelBuffer: try o.generateScaledMaskForImage(forInstances: IndexSet(integer: best), from: h))
    let cg = ctx.createCGImage(mi, from: mi.extent, format: .L8, colorSpace: CGColorSpace(name: CGColorSpace.linearGray)!)!
    let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[2]).appendingPathComponent(name + ".png") as CFURL, UTType.png.identifier as CFString, 1, nil)!
    CGImageDestinationAddImage(d, cg, nil); CGImageDestinationFinalize(d)
    print(name, "subjects", o.allInstances.count, "area%", 100*area[best]!/(w*ht))
  } catch { none.append(name) }
} }
print("NO MASK:", none.isEmpty ? "none" : none.joined(separator: " "))
