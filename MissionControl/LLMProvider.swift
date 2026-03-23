import Foundation
import SwiftUI
import Combine

// MARK: - Model Configuration

struct LLMModelConfig: Identifiable, Equatable, Codable {
    let id: String
    let name: String
    let specialty: String
    let icon: String
    let host: String
    let port: Int
    let endpoint: String
    let modelName: String
    let healthPath: String
    let apiFormat: APIFormat

    enum APIFormat: String, Codable {
        case ollama    // POST /api/chat
        case openai    // POST /v1/chat/completions
    }
}

// MARK: - Protocol

protocol LLMProvider {
    var config: LLMModelConfig { get }
    func sendMessage(messages: [[String: String]]) async throws -> String
    func healthCheck() async -> Bool
}

// MARK: - Ollama Provider

struct OllamaProvider: LLMProvider {
    let config: LLMModelConfig

    func sendMessage(messages: [[String: String]]) async throws -> String {
        let url = URL(string: "http://\(config.host):\(config.port)\(config.endpoint)")!
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.timeoutInterval = 120

        let body: [String: Any] = [
            "model": config.modelName,
            "messages": messages,
            "stream": false
        ]
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        let (data, _) = try await URLSession.shared.data(for: request)
        let json = try JSONSerialization.jsonObject(with: data) as? [String: Any]
        guard let message = json?["message"] as? [String: Any],
              let content = message["content"] as? String else {
            throw LLMError.emptyResponse
        }
        return content
    }

    func healthCheck() async -> Bool {
        guard let url = URL(string: "http://\(config.host):\(config.port)\(config.healthPath)") else { return false }
        var request = URLRequest(url: url)
        request.timeoutInterval = 5
        do {
            let (_, response) = try await URLSession.shared.data(for: request)
            return (response as? HTTPURLResponse)?.statusCode == 200
        } catch { return false }
    }
}

// MARK: - vLLM Provider (OpenAI-compatible)

struct VLLMProvider: LLMProvider {
    let config: LLMModelConfig

    func sendMessage(messages: [[String: String]]) async throws -> String {
        let url = URL(string: "http://\(config.host):\(config.port)\(config.endpoint)")!
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("Bearer dummy", forHTTPHeaderField: "Authorization")
        request.timeoutInterval = 120

        let body: [String: Any] = [
            "model": config.modelName,
            "messages": messages,
            "max_tokens": 2048
        ]
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        let (data, _) = try await URLSession.shared.data(for: request)
        let json = try JSONSerialization.jsonObject(with: data) as? [String: Any]
        guard let choices = json?["choices"] as? [[String: Any]],
              let first = choices.first,
              let message = first["message"] as? [String: Any],
              let content = message["content"] as? String else {
            throw LLMError.emptyResponse
        }
        return content
    }

    func healthCheck() async -> Bool {
        guard let url = URL(string: "http://\(config.host):\(config.port)\(config.healthPath)") else { return false }
        var request = URLRequest(url: url)
        request.timeoutInterval = 5
        do {
            let (_, response) = try await URLSession.shared.data(for: request)
            return (response as? HTTPURLResponse)?.statusCode == 200
        } catch { return false }
    }
}

// MARK: - Error

enum LLMError: LocalizedError {
    case emptyResponse
    case connectionFailed

    var errorDescription: String? {
        switch self {
        case .emptyResponse: return "Reponse vide du modele"
        case .connectionFailed: return "Connexion impossible au backend"
        }
    }
}

// MARK: - Provider Manager

class LLMProviderManager: ObservableObject {
    static let availableModels: [LLMModelConfig] = [
        LLMModelConfig(
            id: "qwen3-coder",
            name: "Qwen3-Coder",
            specialty: "Coding",
            icon: "chevron.left.forwardslash.chevron.right",
            host: "<SPARK_IP>",
            port: 11434,
            endpoint: "/api/chat",
            modelName: "qwen3-coder",
            healthPath: "/api/tags",
            apiFormat: .ollama
        ),
        LLMModelConfig(
            id: "nemotron",
            name: "Nemotron 120B",
            specialty: "Raisonnement",
            icon: "brain",
            host: "<SPARK_IP>",
            port: 8000,
            endpoint: "/v1/chat/completions",
            modelName: "nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-NVFP4",
            healthPath: "/health",
            apiFormat: .openai
        )
    ]

    @AppStorage("selectedModelId") private var selectedModelId: String = "qwen3-coder"
    @Published var healthStatus: [String: Bool] = [:]
    @Published var isCheckingHealth = false

    var selectedModel: LLMModelConfig {
        Self.availableModels.first { $0.id == selectedModelId } ?? Self.availableModels[0]
    }

    func selectModel(_ model: LLMModelConfig) {
        selectedModelId = model.id
        Task { await checkHealth(for: model) }
    }

    func provider(for model: LLMModelConfig? = nil) -> any LLMProvider {
        let config = model ?? selectedModel
        switch config.apiFormat {
        case .ollama: return OllamaProvider(config: config)
        case .openai: return VLLMProvider(config: config)
        }
    }

    func checkAllHealth() async {
        await MainActor.run { isCheckingHealth = true }
        for model in Self.availableModels {
            await checkHealth(for: model)
        }
        await MainActor.run { isCheckingHealth = false }
    }

    func checkHealth(for model: LLMModelConfig) async {
        let p = provider(for: model)
        let ok = await p.healthCheck()
        await MainActor.run { healthStatus[model.id] = ok }
    }
}
