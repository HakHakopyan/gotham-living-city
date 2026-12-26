import Foundation
import CoreML
import ImageIO

private struct ExportedModel: Decodable {
    let schema: Int
    let model: String
    let precision: String
    let checkpoint_sha256: String
    let config_sha256: String
    let packages: [String: [String: String]]
}

final class Worker {
    let root: URL
    let names = ["SAM2_1TinyImageEncoderFLOAT16", "SAM2_1TinyPromptEncoderFLOAT16", "SAM2_1TinyMaskDecoderFLOAT16"]
    var imageEncoder: MLModel?
    var promptEncoder: MLModel?
    var decoder: MLModel?
    var modelHashes: [String: [String: String]] = [:]
    var compiled: [URL] = []
    var cachedHash: String?
    var cachedEmbedding: MLFeatureProvider?
    private var exportedModel: ExportedModel?

    init(root: URL) { self.root = root }

    func ensureModels() throws {
        if imageEncoder != nil { return }
        do {
            for name in names {
                modelHashes[name] = try modelFiles(root.appendingPathComponent(name + ".mlpackage"))
            }
            let manifest = root.appendingPathComponent("manifest.json")
            if FileManager.default.fileExists(atPath: manifest.path) {
                try stage("verify exported model") {
                    let artifact = try JSONDecoder().decode(ExportedModel.self, from: Data(contentsOf: manifest))
                    let checkedPackages = Dictionary(uniqueKeysWithValues:
                        modelHashes.map { ($0.key + ".mlpackage", $0.value) })
                    try require(artifact.schema == 1 && artifact.model == "sam2.1-hiera-tiny" &&
                                artifact.precision == "FLOAT16", "unsupported export manifest")
                    try require(artifact.packages == checkedPackages, "package SHA-256 mismatch")
                    exportedModel = artifact
                }
            }
            let first = try stage("load image encoder") { try loadModel(root, names[0]) }
            compiled.append(first.1)
            let second = try stage("load prompt encoder") { try loadModel(root, names[1]) }
            compiled.append(second.1)
            let third = try stage("load mask decoder") { try loadModel(root, names[2]) }
            compiled.append(third.1)
            imageEncoder = first.0
            promptEncoder = second.0
            decoder = third.0
        } catch {
            close()
            throw error
        }
    }

    func close() {
        cachedEmbedding = nil
        exportedModel = nil
        cachedHash = nil
        imageEncoder = nil
        promptEncoder = nil
        decoder = nil
        for path in compiled { try? FileManager.default.removeItem(at: path) }
        compiled.removeAll()
    }

    func handle(input: String, promptPath: String, output: String) throws {
        let inputURL = URL(fileURLWithPath: input)
        let promptURL = URL(fileURLWithPath: promptPath)
        let out = URL(fileURLWithPath: output)
        try require(!FileManager.default.fileExists(atPath: out.path), "output already exists: \(out.path)")
        guard let source = CGImageSourceCreateWithURL(inputURL as CFURL, nil), let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else { throw Failure(message: "unable to read input image") }
        let prompt = try JSONDecoder().decode(Prompts.self, from: Data(contentsOf: promptURL))
        try require(prompt.schema == 1 && !prompt.points.isEmpty && prompt.points.contains(where: { $0.label == 1 }), "prompts require schema 1 and at least one foreground point")
        for p in prompt.points {
            try require((p.label == 0 || p.label == 1) && p.x >= 0 && p.y >= 0 && p.x < Double(image.width) && p.y < Double(image.height), "point out of bounds or invalid label: \(p)")
        }
        let start = Date()
        let modelsReused = imageEncoder != nil
        try ensureModels()
        let loaded = Date()
        let imageHash = try hash(inputURL)
        let embeddingReused = cachedHash == imageHash && cachedEmbedding != nil
        let encoded: MLFeatureProvider
        if embeddingReused {
            encoded = cachedEmbedding!
        } else {
            encoded = try stage("image encoder") { try predict(imageEncoder!, ["image": MLFeatureValue(pixelBuffer: pixelBuffer(image))]) }
            cachedHash = imageHash
            cachedEmbedding = encoded
        }
        let imageDone = Date()
        let coords = try MLMultiArray(shape: [1, NSNumber(value: prompt.points.count), 2], dataType: .float32)
        let labels = try MLMultiArray(shape: [1, NSNumber(value: prompt.points.count)], dataType: .int32)
        for (i,p) in prompt.points.enumerated() {
            coords[[0,i,0] as [NSNumber]] = NSNumber(value: p.x * 1024 / Double(image.width))
            coords[[0,i,1] as [NSNumber]] = NSNumber(value: p.y * 1024 / Double(image.height))
            labels[[0,i] as [NSNumber]] = NSNumber(value: p.label)
        }
        let prompts = try stage("prompt encoder") { try predict(promptEncoder!, ["points": MLFeatureValue(multiArray: coords), "labels": MLFeatureValue(multiArray: labels)]) }
        var features: [String: MLFeatureValue] = [:]
        for name in ["image_embedding", "feats_s0", "feats_s1"] { features[name] = MLFeatureValue(multiArray: try array(encoded, name)) }
        features["sparse_embedding"] = MLFeatureValue(multiArray: try array(prompts, "sparse_embeddings"))
        features["dense_embedding"] = MLFeatureValue(multiArray: try array(prompts, "dense_embeddings"))
        let decoded = try stage("mask decoder") { try predict(decoder!, features) }
        let masks = try array(decoded, "low_res_masks"), scores = try array(decoded, "scores")
        try require(scores.count > 0, "decoder returned no scores")
        let best = (0..<scores.count).max { scores[$0].doubleValue < scores[$1].doubleValue }!
        let score = scores[best].doubleValue
        try require(score.isFinite, "decoder returned invalid score")
        let bytes = try maskBytes(masks, index: best, width: image.width, height: image.height)
        try FileManager.default.createDirectory(at: out, withIntermediateDirectories: false)
        do {
            let maskURL = out.appendingPathComponent("mask.png")
            try writeMask(bytes, width: image.width, height: image.height, to: maskURL)
            let finished = Date()
            var receipt: [String: Any] = [
                "schema": 1,
                "model": exportedModel?.model ?? "apple/coreml-sam2.1-tiny",
                "model_files_sha256": modelHashes,
                "worker_pid": ProcessInfo.processInfo.processIdentifier,
                "models_reused": modelsReused,
                "embedding_reused": embeddingReused,
                "image_sha256": imageHash,
                "prompts_sha256": try hash(promptURL),
                "mask_sha256": try hash(maskURL),
                "width": image.width,
                "height": image.height,
                "points": prompt.points.map { ["x": $0.x, "y": $0.y, "label": Double($0.label)] },
                "candidate": best,
                "score": score,
                "threshold": 0,
                "resize": "1024x1024 stretch; bilinear logits to input dimensions",
                "compute_units": "cpuAndGPU",
                "seconds": [
                    "model_load_and_compile": loaded.timeIntervalSince(start),
                    "image_encoder": imageDone.timeIntervalSince(loaded),
                    "prompt_decoder_output": finished.timeIntervalSince(imageDone),
                    "total": finished.timeIntervalSince(start)
                ]
            ]
            if let artifact = exportedModel {
                receipt["checkpoint_sha256"] = artifact.checkpoint_sha256
                receipt["config_sha256"] = artifact.config_sha256
            }
            let json = try JSONSerialization.data(withJSONObject: receipt, options: [.prettyPrinted, .sortedKeys])
            try json.write(to: out.appendingPathComponent("receipt.json"), options: .atomic)
        } catch { try? FileManager.default.removeItem(at: out); throw error }
    }
}
