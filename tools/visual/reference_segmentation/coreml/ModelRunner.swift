import Foundation
import CoreML
import CoreImage
import CoreVideo
import ImageIO
import UniformTypeIdentifiers
import CryptoKit

func loadModel(_ root: URL, _ name: String) throws -> (MLModel, URL) {
    let package = root.appendingPathComponent(name + ".mlpackage")
    try require(FileManager.default.fileExists(atPath: package.path), "missing model \(package.path)")
    let compiled = try MLModel.compileModel(at: package)
    let config = MLModelConfiguration()
    config.computeUnits = .cpuAndGPU
    do {
        return (try MLModel(contentsOf: compiled, configuration: config), compiled)
    } catch {
        try? FileManager.default.removeItem(at: compiled)
        throw error
    }
}
func predict(_ model: MLModel, _ values: [String: MLFeatureValue]) throws -> MLFeatureProvider {
    return try model.prediction(from: MLDictionaryFeatureProvider(dictionary: values))
}
func array(_ provider: MLFeatureProvider, _ name: String) throws -> MLMultiArray {
    guard let value = provider.featureValue(for: name)?.multiArrayValue else {
        throw Failure(message: "model missing output \(name); got \(provider.featureNames.sorted())")
    }
    return value
}
func pixelBuffer(_ input: CGImage) throws -> CVPixelBuffer {
    var result: CVPixelBuffer?
    let attrs: [CFString: Any] = [kCVPixelBufferCGImageCompatibilityKey: true, kCVPixelBufferCGBitmapContextCompatibilityKey: true]
    let status = CVPixelBufferCreate(kCFAllocatorDefault, 1024, 1024, kCVPixelFormatType_32ARGB, attrs as CFDictionary, &result)
    guard status == kCVReturnSuccess, let buffer = result else { throw Failure(message: "pixel buffer creation failed: \(status)") }
    let image = CIImage(cgImage: input, options: [.colorSpace: NSNull()])
    let scaled = image.transformed(by: CGAffineTransform(scaleX: 1024.0 / CGFloat(input.width), y: 1024.0 / CGFloat(input.height)))
    CIContext(options: [.outputColorSpace: NSNull()]).render(scaled, to: buffer)
    return buffer
}
