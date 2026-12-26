import Foundation
import CoreML
import CoreImage
import CoreVideo
import ImageIO
import UniformTypeIdentifiers
import CryptoKit
import Darwin

struct Point: Decodable { let x: Double; let y: Double; let label: Int }
struct Prompts: Decodable { let schema: Int; let points: [Point] }
struct Failure: LocalizedError {
    let message: String
    var errorDescription: String? { message }
}
func require(_ condition: Bool, _ message: String) throws {
    if !condition { throw Failure(message: message) }
}
func stage<T>(_ name: String, _ body: () throws -> T) throws -> T {
    do { return try body() }
    catch { throw Failure(message: "\(name): \(error.localizedDescription)") }
}
func hash(_ url: URL) throws -> String {
    let digest = SHA256.hash(data: try Data(contentsOf: url))
    return digest.map { String(format: "%02x", $0) }.joined()
}
func modelFiles(_ directory: URL) throws -> [String: String] {
    guard let enumerator = FileManager.default.enumerator(at: directory, includingPropertiesForKeys: [.isRegularFileKey]) else {
        throw Failure(message: "cannot enumerate model \(directory.path)")
    }
    var result: [String: String] = [:]
    for case let file as URL in enumerator {
        if try file.resourceValues(forKeys: [.isRegularFileKey]).isRegularFile == true {
            let rel = String(file.path.dropFirst(directory.path.count + 1))
            result[rel] = try hash(file)
        }
    }
    try require(!result.isEmpty, "model package is empty: \(directory.path)")
    return result
}
func run() throws {
    let args = Array(CommandLine.arguments.dropFirst())
    if args == ["--self-test"] {
        let logits = try MLMultiArray(shape: [1, 1, 2, 2], dataType: .float32)
        logits[[0,0,0,0] as [NSNumber]] = -1
        logits[[0,0,0,1] as [NSNumber]] = 1
        logits[[0,0,1,0] as [NSNumber]] = 1
        logits[[0,0,1,1] as [NSNumber]] = -1
        try require(Array(maskBytes(logits, index: 0, width: 2, height: 2)) == [0,255,255,0], "self-test: mask order or threshold mismatch")
        print("self-test: binary mask order and threshold passed")
        return
    }
    try require(args.count == 3 && args[0] == "--serve" && args[1] == "--models", "usage: sam21_mask --serve --models DIR")
    let protocolDescriptor = dup(STDOUT_FILENO)
    try require(protocolDescriptor >= 0 && dup2(STDERR_FILENO, STDOUT_FILENO) >= 0, "cannot isolate protocol stdout")
    let protocolOutput = FileHandle(fileDescriptor: protocolDescriptor, closeOnDealloc: true)
    let worker = Worker(root: URL(fileURLWithPath: args[2]))
    defer { worker.close() }
    while let line = readLine() {
        var response: [String: Any]
        do {
            guard let data = line.data(using: .utf8), let object = try JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let input = object["image"] as? String, let prompts = object["prompts"] as? String, let out = object["out"] as? String,
                  input.hasPrefix("/"), prompts.hasPrefix("/"), out.hasPrefix("/") else {
                throw Failure(message: "request requires absolute image, prompts, and out paths")
            }
            try worker.handle(input: input, promptPath: prompts, output: out)
            response = ["ok": true, "pid": ProcessInfo.processInfo.processIdentifier]
        } catch {
            response = ["ok": false, "error": error.localizedDescription]
        }
        let data = try JSONSerialization.data(withJSONObject: response, options: [.sortedKeys])
        protocolOutput.write(data)
        protocolOutput.write(Data([10]))
    }
}
do { try run() } catch { fputs("sam21_mask: \(error.localizedDescription)\n", stderr); exit(1) }
