import Foundation
import CoreML
import CoreImage
import CoreVideo
import ImageIO
import UniformTypeIdentifiers
import CryptoKit

func maskBytes(_ logits: MLMultiArray, index: Int, width: Int, height: Int) throws -> Data {
    let shape = logits.shape.map { $0.intValue }
    try require(shape.count == 4 && shape[0] == 1 && index < shape[1], "unexpected mask shape \(shape)")
    let mh = shape[2], mw = shape[3]
    try require(mh > 0 && mw > 0, "empty model mask")
    var pixels = [UInt8](repeating: 0, count: width * height)
    func value(_ y: Int, _ x: Int) -> Double { logits[[0, index, y, x] as [NSNumber]].doubleValue }
    for y in 0..<height {
        let sy = max(0, min(Double(mh-1), (Double(y)+0.5)*Double(mh)/Double(height)-0.5))
        let y0 = Int(floor(sy)), y1 = min(y0+1, mh-1), fy = sy-Double(y0)
        for x in 0..<width {
            let sx = max(0, min(Double(mw-1), (Double(x)+0.5)*Double(mw)/Double(width)-0.5))
            let x0 = Int(floor(sx)), x1 = min(x0+1, mw-1), fx = sx-Double(x0)
            let v0 = value(y0,x0)*(1-fx) + value(y0,x1)*fx
            let v1 = value(y1,x0)*(1-fx) + value(y1,x1)*fx
            pixels[y*width+x] = v0*(1-fy)+v1*fy > 0 ? 255 : 0
        }
    }
    return Data(pixels)
}
func writeMask(_ data: Data, width: Int, height: Int, to url: URL) throws {
    guard let provider = CGDataProvider(data: data as CFData),
          let image = CGImage(width: width, height: height, bitsPerComponent: 8, bitsPerPixel: 8, bytesPerRow: width, space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.none.rawValue), provider: provider, decode: nil, shouldInterpolate: false, intent: .defaultIntent),
          let destination = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil) else {
        throw Failure(message: "could not construct output PNG")
    }
    CGImageDestinationAddImage(destination, image, nil)
    try require(CGImageDestinationFinalize(destination), "failed to write PNG")
}
