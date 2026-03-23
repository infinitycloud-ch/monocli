//
//  PlaybookGeneratorService.swift
//  MonoCLI-MissionControl
//
//  Service de génération intelligente de playbooks YAML via OpenAI GPT-4
//

import Foundation

@MainActor
class PlaybookGeneratorService: ObservableObject {
    private let apiKey = "YOUR_OPENAI_API_KEY"
    private let baseURL = "https://api.openai.com/v1/chat/completions"

    @Published var isGenerating = false
    @Published var generationProgress = ""
    @Published var lastError: String?
    @Published var detailedProgress = [String]()

    func generatePlaybookFromContent(_ content: String, fileName: String, playbooksPath: String) async throws -> String {
        isGenerating = true
        generationProgress = "Initialisation..."
        lastError = nil
        detailedProgress.removeAll()

        await addProgressStep("🔍 Analyse du contenu déposé...")
        await addProgressStep("📄 Fichier: \(fileName)")
        await addProgressStep("📝 Contenu: \(content.count) caractères")

        // Détecter le type de contenu
        let contentType = detectContentType(content)
        await addProgressStep("🎯 Type détecté: \(contentType)")

        let request = try createPlaybookGenerationRequest(content: content, fileName: fileName, contentType: contentType)

        await addProgressStep("🌐 Connexion à OpenAI GPT-4...")
        generationProgress = "Génération du playbook en cours..."

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let httpResponse = response as? HTTPURLResponse else {
            throw PlaybookError.invalidResponse
        }

        guard httpResponse.statusCode == 200 else {
            let errorMessage = String(data: data, encoding: .utf8) ?? "Erreur inconnue"
            print("🚨 Erreur API OpenAI (\(httpResponse.statusCode)): \(errorMessage)")
            throw PlaybookError.apiError(httpResponse.statusCode, errorMessage)
        }

        await addProgressStep("📨 Réponse reçue, traitement...")
        generationProgress = "Traitement de la réponse GPT-4..."

        let chatResponse = try JSONDecoder().decode(OpenAIChatResponse.self, from: data)

        guard let messageContent = chatResponse.choices.first?.message.content else {
            throw PlaybookError.noContent
        }

        await addProgressStep("📋 Parsing du YAML généré...")

        // Nettoyer et valider le YAML
        let cleanYaml = cleanGeneratedYaml(messageContent)

        await addProgressStep("💾 Sauvegarde du playbook...")

        // Générer nom de fichier intelligent
        let playbookFileName = generateUniqueFileName(from: fileName, yamlContent: cleanYaml, playbooksPath: playbooksPath)
        let fullPath = "\(playbooksPath)/\(playbookFileName)"

        // Sauvegarder sur disque
        try cleanYaml.write(to: URL(fileURLWithPath: fullPath), atomically: true, encoding: String.Encoding.utf8)

        await addProgressStep("✅ Playbook créé: \(playbookFileName)")
        await addProgressStep("🎉 Génération terminée avec succès!")

        isGenerating = false
        generationProgress = "Terminé - Playbook généré: \(playbookFileName)"

        return playbookFileName
    }

    private func detectContentType(_ content: String) -> String {
        let contentLower = content.lowercased()

        if contentLower.contains("name:") && contentLower.contains("tasks:") {
            return "YAML partiel"
        } else if contentLower.contains("name:") || contentLower.contains("description:") {
            return "YAML incomplet"
        } else if content.contains("\n") && content.count > 100 {
            return "Description textuelle"
        } else {
            return "Instructions courtes"
        }
    }

    private func createPlaybookGenerationRequest(content: String, fileName: String, contentType: String) throws -> URLRequest {
        guard let url = URL(string: baseURL) else {
            throw PlaybookError.invalidURL
        }

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(apiKey)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.timeoutInterval = 120

        let systemPrompt = """
You are an expert at creating YAML playbooks for MonoCLI Jedi system.

MonoCLI is a powerful AI agent with 70 billion parameters. It doesn't need detailed shell commands - it needs high-level objectives in natural language.

REQUIRED PLAYBOOK FORMAT:
```yaml
name: "Exercise Name"
description: "Clear description of the overall goal"
etapes:
  - nom: "Step 1 Title"
    objectif: "Clear high-level instruction for intelligent AI agent"
  - nom: "Step 2 Title"
    objectif: "Another high-level objective without specific commands"
success_criteria:
  - "Verified outcome 1"
  - "Verified outcome 2"
learning_objectives:
  - "Learning objective 1"
  - "Learning objective 2"
```

CRITICAL RULES FOR OBJECTIVES:
1. NEVER generate shell commands (no npx, echo, mkdir, etc.)
2. Write clear, high-level instructions in natural language
3. Delegate execution to the AI agent
4. Focus on WHAT to achieve, not HOW to do it
5. Each objective should be actionable but not prescriptive

GOOD OBJECTIVE EXAMPLES:
- "Create a basic React application with necessary dependencies"
- "Set up a Python virtual environment for the project"
- "Implement a simple calculator function with basic operations"
- "Write unit tests to validate the calculator functionality"
- "Create documentation explaining how to use the application"

BAD OBJECTIVE EXAMPLES (NEVER DO THIS):
- "Run npx create-react-app my-app"
- "Execute mkdir -p calculator_project"
- "Use echo to print messages"

GENERAL RULES:
1. Maximum 3-8 steps per playbook
2. Each step should be a logical milestone
3. Think of it as a sprint with clear deliverables
4. Focus on learning outcomes and practical results
5. Write for an intelligent agent that can figure out implementation details

Generate a YAML playbook with natural language objectives, NOT shell commands.
"""

        let userPrompt = """
Contenu déposé: \(contentType)
Fichier source: \(fileName)

Contenu:
\(content)

Crée un playbook YAML complet et fonctionnel basé sur ce contenu.
"""

        let chatRequest = OpenAIChatRequest(
            model: "gpt-4o-mini",
            messages: [
                OpenAIChatMessage(role: "system", content: systemPrompt),
                OpenAIChatMessage(role: "user", content: userPrompt)
            ],
            maxCompletionTokens: 2000,
            responseFormat: ResponseFormat(
                type: "json_schema",
                jsonSchema: JsonSchema(
                    name: "playbook_yaml",
                    strict: true,
                    schema: createPlaybookSchema()
                )
            )
        )

        request.httpBody = try JSONEncoder().encode(chatRequest)
        return request
    }

    private func createPlaybookSchema() -> [String: Any] {
        return [
            "type": "object",
            "properties": [
                "yaml_content": [
                    "type": "string",
                    "description": "Le contenu YAML complet du playbook avec format 'etapes' (pas 'tasks') et objectifs en langage naturel (pas de commandes shell)"
                ]
            ],
            "additionalProperties": false,
            "required": ["yaml_content"]
        ]
    }

    private func cleanGeneratedYaml(_ content: String) -> String {
        var cleaned = content.trimmingCharacters(in: .whitespacesAndNewlines)

        // Enlever les blocs markdown
        if cleaned.hasPrefix("```yaml") {
            cleaned = String(cleaned.dropFirst(7))
        } else if cleaned.hasPrefix("```") {
            cleaned = String(cleaned.dropFirst(3))
        }

        if cleaned.hasSuffix("```") {
            cleaned = String(cleaned.dropLast(3))
        }

        // Si c'est du JSON structuré, extraire le yaml_content
        if cleaned.hasPrefix("{") {
            do {
                if let data = cleaned.data(using: .utf8),
                   let json = try JSONSerialization.jsonObject(with: data) as? [String: Any],
                   let yamlContent = json["yaml_content"] as? String {
                    cleaned = yamlContent
                }
            } catch {
                print("⚠️ Erreur parsing JSON, utilisation directe")
            }
        }

        return cleaned.trimmingCharacters(in: .whitespacesAndNewlines)
    }

    private func generateUniqueFileName(from originalName: String, yamlContent: String, playbooksPath: String) -> String {
        // Essayer d'extraire le nom du playbook depuis le YAML
        let intelligentName = extractPlaybookName(from: yamlContent)

        let timestamp = Int(Date().timeIntervalSince1970)
        let sanitized = intelligentName
            .lowercased()
            .replacingOccurrences(of: " ", with: "_")
            .replacingOccurrences(of: "[^a-zA-Z0-9_-]", with: "", options: .regularExpression)
            .prefix(20) // Limiter à 20 caractères

        let fileName = "\(sanitized)_\(timestamp).yaml"

        // Vérifier que le fichier n'existe pas déjà
        let fullPath = "\(playbooksPath)/\(fileName)"
        if FileManager.default.fileExists(atPath: fullPath) {
            return "playbook_\(timestamp).yaml" // Fallback
        }

        return fileName
    }

    private func extractPlaybookName(from yamlContent: String) -> String {
        let lines = yamlContent.components(separatedBy: .newlines)

        for line in lines {
            if line.trimmingCharacters(in: .whitespaces).hasPrefix("name:") {
                let nameValue = line.components(separatedBy: "name:")[1]
                    .trimmingCharacters(in: .whitespaces)
                    .trimmingCharacters(in: CharacterSet(charactersIn: "\"'"))

                // Nettoyer et simplifier le nom
                let cleaned = nameValue
                    .replacingOccurrences(of: "Exercise:", with: "")
                    .replacingOccurrences(of: "Épreuve:", with: "")
                    .replacingOccurrences(of: "Tutorial:", with: "")
                    .trimmingCharacters(in: .whitespaces)

                if !cleaned.isEmpty && cleaned.count > 3 {
                    return cleaned
                }
            }
        }

        // Fallback: analyser le contenu pour deviner le sujet
        let content = yamlContent.lowercased()
        if content.contains("calculator") || content.contains("calculatrice") {
            return "calculator_exercise"
        } else if content.contains("python") {
            return "python_exercise"
        } else if content.contains("git") {
            return "git_exercise"
        } else if content.contains("flask") || content.contains("web") {
            return "web_exercise"
        } else if content.contains("database") || content.contains("sql") {
            return "database_exercise"
        }

        return "custom_exercise"
    }

    private func addProgressStep(_ message: String) async {
        detailedProgress.append(message)
        try? await Task.sleep(nanoseconds: 200_000_000) // 0.2s delay
    }
}

// MARK: - Data Models

struct OpenAIChatRequest: Codable {
    let model: String
    let messages: [OpenAIChatMessage]
    let maxCompletionTokens: Int
    let responseFormat: ResponseFormat?

    enum CodingKeys: String, CodingKey {
        case model, messages
        case maxCompletionTokens = "max_completion_tokens"
        case responseFormat = "response_format"
    }
}

struct ResponseFormat: Codable {
    let type: String
    let jsonSchema: JsonSchema

    enum CodingKeys: String, CodingKey {
        case type
        case jsonSchema = "json_schema"
    }
}

struct JsonSchema: Codable {
    let name: String
    let schema: [String: Any]
    let strict: Bool

    init(name: String, strict: Bool, schema: [String: Any]) {
        self.name = name
        self.strict = strict
        self.schema = schema
    }

    func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        try container.encode(name, forKey: .name)
        try container.encode(strict, forKey: .strict)
        try container.encode(AnyCodable(schema), forKey: .schema)
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        self.name = try container.decode(String.self, forKey: .name)
        self.strict = try container.decode(Bool.self, forKey: .strict)
        self.schema = [:]
    }

    enum CodingKeys: String, CodingKey {
        case name, schema, strict
    }
}

struct AnyCodable: Codable {
    let value: Any

    init(_ value: Any) {
        self.value = value
    }

    func encode(to encoder: Encoder) throws {
        var container = encoder.singleValueContainer()
        if let intValue = value as? Int {
            try container.encode(intValue)
        } else if let stringValue = value as? String {
            try container.encode(stringValue)
        } else if let boolValue = value as? Bool {
            try container.encode(boolValue)
        } else if let arrayValue = value as? [Any] {
            try container.encode(arrayValue.map(AnyCodable.init))
        } else if let dictValue = value as? [String: Any] {
            try container.encode(dictValue.mapValues(AnyCodable.init))
        }
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.singleValueContainer()
        if let intValue = try? container.decode(Int.self) {
            value = intValue
        } else if let stringValue = try? container.decode(String.self) {
            value = stringValue
        } else if let boolValue = try? container.decode(Bool.self) {
            value = boolValue
        } else {
            throw DecodingError.typeMismatch(AnyCodable.self, DecodingError.Context(codingPath: decoder.codingPath, debugDescription: "Type non supporté"))
        }
    }
}

struct OpenAIChatMessage: Codable {
    let role: String
    let content: String
}

struct OpenAIChatResponse: Codable {
    let choices: [Choice]

    struct Choice: Codable {
        let message: OpenAIChatMessage
    }
}

enum PlaybookError: Error, LocalizedError {
    case invalidURL
    case invalidResponse
    case apiError(Int, String)
    case noContent
    case invalidYamlFormat

    var errorDescription: String? {
        switch self {
        case .invalidURL:
            return "URL invalide pour l'API OpenAI"
        case .invalidResponse:
            return "Réponse invalide de l'API OpenAI"
        case .apiError(let code, let message):
            return "Erreur API (\(code)): \(message)"
        case .noContent:
            return "Aucun contenu reçu de l'API"
        case .invalidYamlFormat:
            return "Format YAML invalide dans la réponse"
        }
    }
}