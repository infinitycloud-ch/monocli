import SwiftUI
import Foundation

struct JediInstructionsView: View {
    @State private var selectedAgent = "strategist"
    @State private var instructions: [String: String] = [:]
    @State private var currentInstructions = ""
    @State private var isEditing = false
    @State private var lastSave = Date()
    @State private var showingSaveConfirmation = false

    private let agents = [
        ("strategist", "🧠 Agent Stratège", "mono/agents/strategist.py"),
        ("scribe", "📝 Padawan Scrib", "mono/agents/scribe.py"),
        ("commands", "⚡ Commandes Système", "mono/agents/commands.txt"),
        ("prompts", "💬 Prompts Templates", "mono/prompts/templates.txt")
    ]

    var body: some View {
        VStack(spacing: 0) {
            // Header
            HStack {
                Label("🎯 Instructions Jedi", systemImage: "command.square")
                    .font(.title2)
                    .fontWeight(.bold)

                Spacer()

                // Sélecteur d'agent
                Picker("Agent", selection: $selectedAgent) {
                    ForEach(agents, id: \.0) { agent in
                        Text(agent.1).tag(agent.0)
                    }
                }
                .pickerStyle(SegmentedPickerStyle())
                .frame(width: 400)

                Spacer()

                // Boutons d'action
                HStack {
                    Button(action: { isEditing.toggle() }) {
                        HStack {
                            Image(systemName: isEditing ? "eye.fill" : "pencil")
                            Text(isEditing ? "Mode Lecture" : "Éditer")
                        }
                        .foregroundColor(.white)
                        .padding(.horizontal, 12)
                        .padding(.vertical, 6)
                        .background(isEditing ? Color.orange : Color.blue)
                        .cornerRadius(8)
                    }
                    .buttonStyle(.plain)

                    if isEditing {
                        Button(action: saveInstructions) {
                            HStack {
                                Image(systemName: "checkmark.circle.fill")
                                Text("Sauver")
                            }
                            .foregroundColor(.white)
                            .padding(.horizontal, 12)
                            .padding(.vertical, 6)
                            .background(Color.green)
                            .cornerRadius(8)
                        }
                        .buttonStyle(.plain)
                    }

                    Button(action: reloadInstructions) {
                        HStack {
                            Image(systemName: "arrow.clockwise")
                            Text("Recharger")
                        }
                        .font(.caption)
                        .padding(.horizontal, 8)
                        .padding(.vertical, 4)
                        .background(Color.blue.opacity(0.1))
                        .cornerRadius(6)
                    }
                    .buttonStyle(.plain)
                }

                Text("Dernière maj: \(formatTime(lastSave))")
                    .font(.caption2)
                    .foregroundColor(.secondary)
            }
            .padding()
            .background(Color(.controlBackgroundColor))

            Divider()

            HSplitView {
                // Colonne gauche - Informations agent
                VStack(alignment: .leading, spacing: 16) {
                    GroupBox(label: Label("Agent Sélectionné", systemImage: "info.circle.fill")) {
                        VStack(alignment: .leading, spacing: 8) {
                            HStack {
                                Text("Nom:")
                                    .fontWeight(.medium)
                                Text(getAgentName())
                                    .foregroundColor(.secondary)
                            }

                            HStack {
                                Text("Fichier:")
                                    .fontWeight(.medium)
                                Text(getAgentPath())
                                    .font(.system(.caption, design: .monospaced))
                                    .foregroundColor(.secondary)
                            }

                            HStack {
                                Text("Type:")
                                    .fontWeight(.medium)
                                Text(getAgentType())
                                    .foregroundColor(.secondary)
                            }

                            HStack {
                                Text("Status:")
                                    .fontWeight(.medium)
                                HStack {
                                    Circle()
                                        .fill(isAgentActive() ? .green : .red)
                                        .frame(width: 8, height: 8)
                                    Text(isAgentActive() ? "Actif" : "Inactif")
                                        .font(.caption)
                                }
                            }
                        }
                        .padding(.vertical, 4)
                    }

                    GroupBox(label: Label("Actions Rapides", systemImage: "bolt.fill")) {
                        VStack(spacing: 8) {
                            Button(action: testAgent) {
                                HStack {
                                    Image(systemName: "play.circle")
                                    Text("Tester Agent")
                                }
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 6)
                                .background(Color.blue.opacity(0.1))
                                .cornerRadius(6)
                            }
                            .buttonStyle(.plain)

                            Button(action: restartAgent) {
                                HStack {
                                    Image(systemName: "arrow.clockwise.circle")
                                    Text("Redémarrer Agent")
                                }
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 6)
                                .background(Color.orange.opacity(0.1))
                                .cornerRadius(6)
                            }
                            .buttonStyle(.plain)

                            if selectedAgent == "strategist" {
                                Button(action: openTerminal) {
                                    HStack {
                                        Image(systemName: "terminal")
                                        Text("Terminal Direct")
                                    }
                                    .frame(maxWidth: .infinity)
                                    .padding(.vertical, 6)
                                    .background(Color.green.opacity(0.1))
                                    .cornerRadius(6)
                                }
                                .buttonStyle(.plain)
                            }
                        }
                    }

                    Spacer()
                }
                .frame(minWidth: 300)
                .padding()

                // Colonne droite - Éditeur d'instructions
                VStack(alignment: .leading, spacing: 0) {
                    HStack {
                        Text("Instructions & Configuration")
                            .font(.headline)
                        Spacer()
                        if isEditing {
                            Text("⚠️ Mode Édition Actif")
                                .font(.caption)
                                .foregroundColor(.orange)
                                .padding(.horizontal, 6)
                                .padding(.vertical, 2)
                                .background(Color.orange.opacity(0.1))
                                .cornerRadius(4)
                        }
                    }
                    .padding()

                    ScrollView {
                        if isEditing {
                            TextEditor(text: $currentInstructions)
                                .font(.system(.body, design: .monospaced))
                                .padding()
                                .background(Color(.textBackgroundColor))
                                .border(Color(.separatorColor), width: 1)
                        } else {
                            Text(currentInstructions)
                                .font(.system(.body, design: .monospaced))
                                .textSelection(.enabled)
                                .padding()
                                .frame(maxWidth: .infinity, alignment: .leading)
                                .background(Color(.controlBackgroundColor))
                        }
                    }
                    .padding([.horizontal, .bottom])
                }
                .frame(minWidth: 600)
            }
        }
        .onAppear(perform: loadAllInstructions)
        .onChange(of: selectedAgent) { _ in
            loadCurrentInstructions()
        }
        .alert("Instructions sauvegardées", isPresented: $showingSaveConfirmation) {
            Button("OK", role: .cancel) { }
        } message: {
            Text("Les instructions de l'agent \(getAgentName()) ont été mises à jour avec succès.")
        }
    }

    // MARK: - Actions
    private func loadAllInstructions() {
        for agent in agents {
            loadInstructionsForAgent(agent.0, path: agent.2)
        }
        loadCurrentInstructions()
    }

    private func loadInstructionsForAgent(_ agentId: String, path: String) {
        let fullPath = "~//moulinsart/projects/mono-cli/\(path)"

        if FileManager.default.fileExists(atPath: fullPath) {
            do {
                let content = try String(contentsOfFile: fullPath, encoding: .utf8)
                instructions[agentId] = content
            } catch {
                instructions[agentId] = "Erreur de chargement: \(error.localizedDescription)"
            }
        } else {
            // Créer le fichier s'il n'existe pas
            instructions[agentId] = getDefaultInstructions(for: agentId)
            createInstructionFile(path: fullPath, content: instructions[agentId] ?? "")
        }
    }

    private func loadCurrentInstructions() {
        currentInstructions = instructions[selectedAgent] ?? ""
    }

    private func saveInstructions() {
        instructions[selectedAgent] = currentInstructions

        let agentData = agents.first { $0.0 == selectedAgent }
        if let agentPath = agentData?.2 {
            let fullPath = "~//moulinsart/projects/mono-cli/\(agentPath)"

            do {
                try currentInstructions.write(toFile: fullPath, atomically: true, encoding: .utf8)
                lastSave = Date()
                showingSaveConfirmation = true
            } catch {
                print("Erreur sauvegarde: \(error)")
            }
        }
    }

    private func reloadInstructions() {
        loadAllInstructions()
    }

    private func createInstructionFile(path: String, content: String) {
        // Créer le répertoire parent si nécessaire
        let url = URL(fileURLWithPath: path)
        let parentDir = url.deletingLastPathComponent()

        do {
            try FileManager.default.createDirectory(at: parentDir, withIntermediateDirectories: true)
            try content.write(to: url, atomically: true, encoding: .utf8)
        } catch {
            print("Erreur création fichier: \(error)")
        }
    }

    private func testAgent() {
        // Tester l'agent sélectionné
        print("Test de l'agent \(selectedAgent)")
    }

    private func restartAgent() {
        // Redémarrer l'agent sélectionné
        print("Redémarrage de l'agent \(selectedAgent)")
    }

    private func openTerminal() {
        let script = """
        tell application "Terminal"
            activate
            do script "cd '~//moulinsart/projects/mono-cli' && python3 mono/agents/strategist.py"
        end tell
        """

        if let scriptObject = NSAppleScript(source: script) {
            var error: NSDictionary?
            scriptObject.executeAndReturnError(&error)
        }
    }

    // MARK: - Helper methods
    private func getAgentName() -> String {
        return agents.first { $0.0 == selectedAgent }?.1 ?? "Inconnu"
    }

    private func getAgentPath() -> String {
        return agents.first { $0.0 == selectedAgent }?.2 ?? "N/A"
    }

    private func getAgentType() -> String {
        switch selectedAgent {
        case "strategist": return "Agent Principal"
        case "scribe": return "Analyseur Sessions"
        case "commands": return "Configuration Commandes"
        case "prompts": return "Templates Prompts"
        default: return "Autre"
        }
    }

    private func isAgentActive() -> Bool {
        // Vérifier si l'agent est actif (logique à implémenter)
        return selectedAgent == "strategist" // Exemple simple
    }

    private func getDefaultInstructions(for agentId: String) -> String {
        switch agentId {
        case "strategist":
            return """
# Agent Stratège MonoCLI - Instructions

## Commandes disponibles:
- hello: Saluer l'agent
- status: État du système
- memory: Statistiques mémoire
- logs: Sessions disponibles
- observ: Ouvrir observatoire
- doctrine: Afficher doctrine
- help: Aide complète
- quit/exit: Quitter

## Comportement:
- Réponses courtes et précises
- Session logging automatique
- Architecture Table Rase uniquement
"""

        case "scribe":
            return """
# Padawan Scrib - Configuration

## Surveillance:
- Fréquence: 10 secondes
- Sessions: *.log
- Base: monocli.db

## Analyse:
- Patterns d'interaction
- Commandes fréquentes
- Stratégies réussies

## Sauvegarde:
- Table strategies
- Table best_practices
- Notification WebSocket
"""

        case "commands":
            return """
# Commandes Système MonoCLI

## Principales:
hello,status,memory,logs,observ,doctrine,help,quit,exit

## Aliases:
h=help
s=status
m=memory
o=observ
q=quit

## Restrictions:
- Pas de commandes système dangereuses
- Architecture Table Rase uniquement
- Logging obligatoire
"""

        case "prompts":
            return """
# Templates Prompts MonoCLI

## Salutation:
"Bonjour ! Je suis votre Agent Stratège MonoCLI."

## Status:
"✅ Observatoire MonoCLI opérationnel - Architecture Table Rase"

## Erreur:
"🤔 Commande inconnue: '{command}' (tapez 'help' pour l'aide)"

## Aide:
🧠 Commandes disponibles:
  hello     - Saluer l'agent
  status    - État du système
  memory    - Statistiques mémoire
  logs      - Lister sessions
  observ    - Ouvrir observatoire
  doctrine  - Ordres du Maître
  quit      - Quitter
  help      - Cette aide
"""

        default:
            return "# Instructions par défaut\n\nContenu à définir..."
        }
    }

    private func formatTime(_ date: Date) -> String {
        let formatter = DateFormatter()
        formatter.timeStyle = .short
        return formatter.string(from: date)
    }
}