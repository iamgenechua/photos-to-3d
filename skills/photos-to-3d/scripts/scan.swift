import Foundation
import RealityKit
import ImageIO
import CoreVideo
import CoreGraphics
// scan <cutDir> <outBase> <preview|reduced|medium|full|raw> <normal|high> [names to leave out, comma separated]
// Apple photogrammetry on pre-cut photos with explicit object masks (<name>.jpg + <name>.mask.png), so only the object can be matched.
// Writes <outBase>.usdz and <outBase>.poses.json {name: [tx,ty,tz, qx,qy,qz,qw]}  (camera to world, camera looks along -z)
setvbuf(stdout, nil, _IOLBF, 0)
let a = CommandLine.arguments
let dir = URL(fileURLWithPath: a[1]), skip = Set(a.count > 5 ? a[5].split(separator: ",").map(String.init) : [])
let names = try FileManager.default.contentsOfDirectory(atPath: a[1]).filter { $0.hasSuffix(".jpg") }.map { String($0.dropLast(4)) }.filter { !skip.contains($0) }.sorted()
func buffer(_ cg: CGImage, _ fmt: OSType) -> CVPixelBuffer {
  var pb: CVPixelBuffer?; let gray = fmt == kCVPixelFormatType_OneComponent8
  CVPixelBufferCreate(nil, cg.width, cg.height, fmt, [kCVPixelBufferIOSurfacePropertiesKey: [:], kCVPixelBufferMetalCompatibilityKey: true] as CFDictionary, &pb)
  CVPixelBufferLockBaseAddress(pb!, [])
  let c = CGContext(data: CVPixelBufferGetBaseAddress(pb!), width: cg.width, height: cg.height, bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(pb!),
    space: gray ? CGColorSpaceCreateDeviceGray() : CGColorSpace(name: CGColorSpace.sRGB)!,
    bitmapInfo: gray ? CGImageAlphaInfo.none.rawValue : CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
  c.draw(cg, in: CGRect(x: 0, y: 0, width: cg.width, height: cg.height)); CVPixelBufferUnlockBaseAddress(pb!, []); return pb!
}
let samples = names.indices.lazy.map { i -> PhotogrammetrySample in
  let s = CGImageSourceCreateWithURL(dir.appendingPathComponent(names[i] + ".jpg") as CFURL, nil)!, m = CGImageSourceCreateWithURL(dir.appendingPathComponent(names[i] + ".mask.png") as CFURL, nil)!
  var p = PhotogrammetrySample(id: i, image: buffer(CGImageSourceCreateImageAtIndex(s, 0, nil)!, kCVPixelFormatType_32BGRA))
  p.objectMask = buffer(CGImageSourceCreateImageAtIndex(m, 0, nil)!, kCVPixelFormatType_OneComponent8)
  p.metadata = (CGImageSourceCopyPropertiesAtIndex(s, 0, nil) as? [String: Any]) ?? [:]; return p
}
var c = PhotogrammetrySession.Configuration()
c.isObjectMaskingEnabled = true; c.featureSensitivity = a[4] == "high" ? .high : .normal; c.sampleOrdering = .unordered
let details: [String: PhotogrammetrySession.Request.Detail] = ["preview": .preview, "reduced": .reduced, "medium": .medium, "full": .full, "raw": .raw]
let s = try PhotogrammetrySession(input: samples, configuration: c), t0 = Date()
func el() -> Int { Int(Date().timeIntervalSince(t0)) }
print("photos", names.count)
Task { do { var last = -1
  for try await o in s.outputs { switch o {
    case .requestProgress(_, let f): let p = Int(f * 10); if p != last { last = p; print("progress \(p*10)% \(el())s") }
    case .requestError(let r, let e): print("ERROR \(r): \(e)")
    case .invalidSample(let id, let why): print("invalid \(names[id]): \(why)")
    case .skippedSample(let id): print("skipped \(names[id])")
    case .automaticDownsampling: print("downsampled to fit memory")
    case .requestComplete(_, let r): if case .poses(let p) = r {
        print("PLACED \(p.posesBySample.count)/\(names.count), not placed:", names.indices.filter { p.posesBySample[$0] == nil }.map { names[$0] }.joined(separator: " "))
        var L: [String: [Float]] = [:]; for (id, q) in p.posesBySample { L[names[id]] = [q.translation.x, q.translation.y, q.translation.z, q.rotation.vector.x, q.rotation.vector.y, q.rotation.vector.z, q.rotation.vector.w] }
        try JSONSerialization.data(withJSONObject: L, options: [.prettyPrinted, .sortedKeys]).write(to: URL(fileURLWithPath: a[2] + ".poses.json"))
      } else { print("model written") }
    case .processingComplete: print("COMPLETE \(el())s"); exit(0)
    case .processingCancelled: exit(2)
    default: break } }
} catch { print("FATAL", error); exit(3) } }
try s.process(requests: [.poses, .modelFile(url: URL(fileURLWithPath: a[2] + ".usdz"), detail: details[a[3]]!)])
RunLoop.main.run()
