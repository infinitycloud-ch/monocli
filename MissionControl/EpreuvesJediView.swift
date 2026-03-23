import SwiftUI
import Foundation

// MARK: - Modèles de données pour les résultats d'épreuves
struct EpreuveResultat: Identifiable {
    let id = UUID()
    let logPath: String
    let logFileName: String
    let playbook: String
    let status: EpreuveStatus
    let successRate: Double
    let duration: String
    let timestamp: Date
    let stepCount: Int
    let successfulSteps: Int

    var displayTitle: String {
        "\(logFileName) - \(status.displayText) (\(Int(successRate * 100))%)"
    }

    var displaySubtitle: String {
        "Durée: \(duration) - \(successfulSteps)/\(stepCount) étapes"
    }
}

enum EpreuveStatus {
    case success
    case failure
    case partial

    var displayText: String {
        switch self {
        case .success: return "SUCCÈS"
        case .failure: return "ÉCHEC"
        case .partial: return "PARTIEL"
        }
    }

    var color: Color {
        switch self {
        case .success: return .green
        case .failure: return .red
        case .partial: return .orange
        }
    }
}

struct EpreuvesJediView: View {
    @State private var playbooks: [Playbook] = []
    @State private var showingCreateChat = false
    @State private var expandedPlaybooks: Set<String> = []
    @State private var selectedLogPath: String? = nil
    @State private var selectedLogContent: String = ""
    @State private var selectedPlaybookPath: String? = nil
    @State private var selectedPlaybookContent: String = ""
    @State private var playbookResults: [String: [EpreuveResultat]] = [:]
    @State private var showingDeleteConfirmation = false

    let playbooksPath = "\(NSHomeDirectory())/MonoCLI/Playbooks"
    let sessionLogsPath = "~//moulinsart/projects/mono-cli/session_logs"

    var body: some View {
        VStack(spacing: 0) {
            // Header
            HStack {
                Label("Épreuves Jedi", systemImage: "gamecontroller")
                    .font(.headline)
                    .foregroundColor(.primary)

                Spacer()

                // Bouton créer nouvelle épreuve
                Button(action: { showingCreateChat = true }) {
                    HStack(spacing: 4) {
                        Image(systemName: "plus.circle.fill")
                        Text("Créer Épreuve")
                    }
                    .font(.caption)
                    .padding(.horizontal, 12)
                    .padding(.vertical, 6)
                    .background(Color.green.opacity(0.2))
                    .foregroundColor(.green)
                    .cornerRadius(8)
                }
                .buttonStyle(PlainButtonStyle())

                // Bouton nettoyer playbooks
                Button(action: { showingDeleteConfirmation = true }) {
                    HStack(spacing: 4) {
                        Image(systemName: "trash.circle.fill")
                        Text("Nettoyer")
                    }
                    .font(.caption)
                    .padding(.horizontal, 12)
                    .padding(.vertical, 6)
                    .background(Color.red.opacity(0.2))
                    .foregroundColor(.red)
                    .cornerRadius(8)
                }
                .buttonStyle(PlainButtonStyle())

                // Bouton rafraîchir
                Button(action: {
                    print("🔄 DEBUG: Rafraîchissement manuel déclenché")
                    loadPlaybooks()
                }) {
                    HStack(spacing: 4) {
                        Image(systemName: "arrow.clockwise")
                        Text("Rafraîchir")
                    }
                    .font(.caption)
                    .padding(.horizontal, 8)
                    .padding(.vertical, 4)
                    .background(Color.blue.opacity(0.1))
                    .cornerRadius(6)
                }
                .buttonStyle(PlainButtonStyle())
            }
            .padding()
            .background(Color(.controlBackgroundColor))

            Divider()

            // Contenu principal
            HSplitView {
                // Zone de glisser-déposer et liste des playbooks
                VStack(alignment: .leading, spacing: 12) {
                    // Zone de génération intelligente de playbooks
                    IntelligentDropZoneView(
                        playbooksPath: playbooksPath,
                        onPlaybookGenerated: {
                            loadPlaybooks()
                        }
                    )

                    // Liste des playbooks
                    VStack(alignment: .leading, spacing: 8) {
                        Text("Bibliothèque de l'Holocron")
                            .font(.headline)
                            .foregroundColor(.primary)

                        if playbooks.isEmpty {
                            VStack(spacing: 12) {
                                Image(systemName: "tray")
                                    .font(.system(size: 48))
                                    .foregroundColor(.secondary)
                                Text("Aucune épreuve disponible")
                                    .font(.caption)
                                    .foregroundColor(.secondary)
                                Text("Glissez des fichiers .yaml ici ou créez une nouvelle épreuve")
                                    .font(.caption2)
                                    .foregroundColor(.secondary)
                                    .multilineTextAlignment(.center)
                            }
                            .frame(maxWidth: .infinity, maxHeight: .infinity)
                        } else {
                            ScrollView {
                                LazyVStack(spacing: 12) {
                                    ForEach(playbooks) { playbook in
                                        ExpandablePlaybookRowView(
                                            playbook: playbook,
                                            results: playbookResults[playbook.filename] ?? [],
                                            isExpanded: expandedPlaybooks.contains(playbook.filename),
                                            selectedLogPath: selectedLogPath,
                                            selectedPlaybookPath: selectedPlaybookPath,
                                            onToggleExpand: {
                                                if expandedPlaybooks.contains(playbook.filename) {
                                                    expandedPlaybooks.remove(playbook.filename)
                                                } else {
                                                    expandedPlaybooks.insert(playbook.filename)
                                                }
                                            },
                                            onLaunch: {
                                                launchPlaybook(playbook)
                                            },
                                            onSelectLog: { logPath in
                                                loadSelectedLog(logPath)
                                            },
                                            onSelectPlaybook: { playbookPath in
                                                loadSelectedPlaybook(playbookPath)
                                            },
                                            onDelete: {
                                                deleteIndividualPlaybook(playbook)
                                            },
                                            onDeleteResult: { result in
                                                deleteIndividualSession(result)
                                            }
                                        )
                                    }
                                }
                                .padding(.vertical, 8)
                            }
                        }
                    }
                }
                .frame(minWidth: 400)
                .padding()

                // Zone d'affichage des logs et playbooks sélectionnés
                VStack(alignment: .leading, spacing: 0) {
                    // Header dynamique
                    HStack {
                        if let selectedLogPath = selectedLogPath {
                            Label("Contenu du Log", systemImage: "doc.text")
                                .font(.headline)
                                .foregroundColor(.primary)

                            Spacer()

                            Text("Fichier: \(URL(fileURLWithPath: selectedLogPath).lastPathComponent)")
                                .font(.caption)
                                .foregroundColor(.secondary)
                        } else if let selectedPlaybookPath = selectedPlaybookPath {
                            Label("Playbook YAML", systemImage: "scroll.fill")
                                .font(.headline)
                                .foregroundColor(.orange)

                            Spacer()

                            Text("Fichier: \(URL(fileURLWithPath: selectedPlaybookPath).lastPathComponent)")
                                .font(.caption)
                                .foregroundColor(.secondary)
                        } else {
                            Label("Contenu", systemImage: "doc")
                                .font(.headline)
                                .foregroundColor(.primary)
                        }
                    }
                    .padding(.horizontal)
                    .padding(.top)

                    ScrollView {
                        if !selectedLogContent.isEmpty {
                            // Affichage du log
                            Text(selectedLogContent)
                                .font(.system(.body, design: .monospaced))
                                .textSelection(.enabled)
                                .padding()
                                .frame(maxWidth: .infinity, alignment: .leading)
                        } else if !selectedPlaybookContent.isEmpty {
                            // Affichage du playbook YAML
                            VStack(alignment: .leading, spacing: 12) {
                                Text(selectedPlaybookContent)
                                    .font(.system(.body, design: .monospaced))
                                    .textSelection(.enabled)
                                    .padding()
                                    .background(Color(.controlBackgroundColor).opacity(0.5))
                                    .cornerRadius(8)
                                    .frame(maxWidth: .infinity, alignment: .leading)

                                // Bouton pour lancer l'épreuve directement depuis le playbook
                                if let selectedPlaybookPath = selectedPlaybookPath,
                                   let playbook = playbooks.first(where: { $0.path == selectedPlaybookPath }) {
                                    HStack {
                                        Spacer()
                                        Button(action: { launchPlaybook(playbook) }) {
                                            HStack(spacing: 8) {
                                                Image(systemName: "play.circle.fill")
                                                Text("Lancer cette Épreuve")
                                            }
                                            .font(.headline)
                                            .padding(.horizontal, 20)
                                            .padding(.vertical, 10)
                                            .background(
                                                LinearGradient(
                                                    colors: [Color.orange, Color.orange.opacity(0.8)],
                                                    startPoint: .topLeading,
                                                    endPoint: .bottomTrailing
                                                )
                                            )
                                            .foregroundColor(.white)
                                            .cornerRadius(12)
                                        }
                                        .buttonStyle(PlainButtonStyle())
                                        Spacer()
                                    }
                                    .padding(.top)
                                }
                            }
                            .padding()
                        } else {
                            // État par défaut
                            VStack(spacing: 20) {
                                Image(systemName: "doc.text.magnifyingglass")
                                    .font(.system(size: 48))
                                    .foregroundColor(.secondary)

                                VStack(spacing: 8) {
                                    Text("Aucun contenu sélectionné")
                                        .font(.headline)
                                        .foregroundColor(.primary)

                                    Text("• Cliquez sur le nom d'un playbook pour voir son contenu YAML\n• Cliquez sur une session pour voir son log d'exécution")
                                        .font(.caption)
                                        .foregroundColor(.secondary)
                                        .multilineTextAlignment(.center)
                                }
                            }
                            .frame(maxWidth: .infinity, maxHeight: .infinity)
                        }
                    }
                }
                .frame(minWidth: 500)

                // Zone de création de playbook (chat)
                if showingCreateChat {
                    PlaybookCreatorView(playbooksPath: playbooksPath) {
                        showingCreateChat = false
                        loadPlaybooks()
                    }
                    .frame(minWidth: 500)
                }
            }
        }
        .onAppear(perform: loadPlaybooks)
        .alert("Nettoyage des Données", isPresented: $showingDeleteConfirmation) {
            Button("Annuler", role: .cancel) { }
            Button("Supprimer Playbooks", role: .destructive) {
                cleanPlaybooks()
            }
            Button("Supprimer Sessions", role: .destructive) {
                cleanSessions()
            }
            Button("Tout Supprimer", role: .destructive) {
                cleanAll()
            }
        } message: {
            Text("Que voulez-vous supprimer ?")
        }
    }

    // MARK: - Fonctions

    private func loadPlaybooks() {
        print("🎮 DEBUG: Chargement des playbooks depuis: \(playbooksPath)")

        let fileManager = FileManager.default

        // Créer le dossier s'il n'existe pas
        if !fileManager.fileExists(atPath: playbooksPath) {
            do {
                try fileManager.createDirectory(atPath: playbooksPath, withIntermediateDirectories: true)
                print("📁 DEBUG: Dossier Playbooks créé")
            } catch {
                print("❌ DEBUG: Erreur création dossier: \(error)")
                return
            }
        }

        do {
            let files = try fileManager.contentsOfDirectory(atPath: playbooksPath)
            let yamlFiles = files.filter { $0.hasSuffix(".yaml") || $0.hasSuffix(".yml") }

            playbooks = yamlFiles.compactMap { filename in
                let fullPath = "\(playbooksPath)/\(filename)"
                guard let attributes = try? fileManager.attributesOfItem(atPath: fullPath),
                      let modificationDate = attributes[.modificationDate] as? Date else {
                    return nil
                }

                return Playbook(
                    filename: filename,
                    path: fullPath,
                    modificationDate: modificationDate
                )
            }
            .sorted { $0.modificationDate > $1.modificationDate }

            print("🎮 DEBUG: \(playbooks.count) playbooks chargés")

        } catch {
            print("❌ DEBUG: Erreur lecture playbooks: \(error)")
        }

        // Charger les résultats APRÈS avoir mis à jour les playbooks
        DispatchQueue.main.async {
            self.loadResultsForPlaybooks()
        }
    }

    // MARK: - Parseur de logs pour l'historique des épreuves

    private func parseLogFile(at path: String) -> EpreuveResultat? {
        do {
            let content = try String(contentsOfFile: path, encoding: .utf8)
            let lines = content.components(separatedBy: .newlines)

            var playbookName = ""
            var status: EpreuveStatus = .failure
            var stepCount = 0
            var successfulSteps = 0
            var startTime: Date?
            var endTime: Date?

            let timeFormatter = DateFormatter()
            timeFormatter.dateFormat = "HH:mm:ss"

            for line in lines {
                // Extraire le nom du playbook
                if line.contains("📋 Playbook:") || line.contains("Épreuve:") {
                    playbookName = extractValue(from: line, after: ":")
                }

                // Compter les étapes
                if line.contains("Étape") && line.contains("/") {
                    if let range = line.range(of: #"Étape \d+/(\d+)"#, options: .regularExpression) {
                        let stepInfo = String(line[range])
                        let components = stepInfo.components(separatedBy: "/")
                        if components.count == 2, let total = Int(components[1]) {
                            stepCount = total
                        }
                    }
                }

                // Compter les succès
                if line.contains("✅ SUCCÈS") || line.contains("✅ Étape terminée avec succès") {
                    successfulSteps += 1
                }

                // Déterminer le statut final par code système binaire
                if line.contains("STATUS_CODE: 1") {
                    status = .success
                } else if line.contains("STATUS_CODE: 0") {
                    status = .failure
                } else if line.contains("Taux de réussite:") && successfulSteps > 0 {
                    status = .partial
                }

                // Extraire les timestamps
                if line.contains("[") && line.contains("]") && startTime == nil {
                    if let timeString = extractTimestamp(from: line) {
                        startTime = timeFormatter.date(from: timeString)
                    }
                }
                if line.contains("[") && line.contains("]") {
                    if let timeString = extractTimestamp(from: line) {
                        endTime = timeFormatter.date(from: timeString)
                    }
                }
            }

            let fileName = URL(fileURLWithPath: path).lastPathComponent
            let fileAttributes = try FileManager.default.attributesOfItem(atPath: path)
            let modificationDate = fileAttributes[.modificationDate] as? Date ?? Date()

            let successRate = stepCount > 0 ? Double(successfulSteps) / Double(stepCount) : 0.0

            let duration = calculateDuration(start: startTime, end: endTime)

            return EpreuveResultat(
                logPath: path,
                logFileName: fileName,
                playbook: playbookName.isEmpty ? "Épreuve" : playbookName,
                status: status,
                successRate: successRate,
                duration: duration,
                timestamp: modificationDate,
                stepCount: stepCount,
                successfulSteps: successfulSteps
            )
        } catch {
            print("❌ Erreur lecture log \(path): \(error)")
            return nil
        }
    }

    private func extractValue(from line: String, after separator: String) -> String {
        guard let range = line.range(of: separator) else { return "" }
        let substring = line[range.upperBound...]
        return String(substring).trimmingCharacters(in: .whitespaces)
    }

    private func extractTimestamp(from line: String) -> String? {
        let pattern = #"\[(\d{2}:\d{2}:\d{2})\]"#
        if let range = line.range(of: pattern, options: .regularExpression) {
            let match = String(line[range])
            return String(match.dropFirst().dropLast()) // Enlever les []
        }
        return nil
    }

    private func extractPlaybookTimestamp(from filename: String) -> String? {
        // Extraire le timestamp d'un nom de fichier (ex: creer_fichier_1762891650.yaml -> 1762891650)
        let pattern = #"_(\d{10})\.ya?ml$"#
        if let range = filename.range(of: pattern, options: .regularExpression) {
            let match = String(filename[range])
            let timestampPart = match.replacingOccurrences(of: "_", with: "").replacingOccurrences(of: ".yaml", with: "").replacingOccurrences(of: ".yml", with: "")
            return timestampPart
        }
        return nil
    }

    private func calculateDuration(start: Date?, end: Date?) -> String {
        guard let start = start, let end = end else { return "N/A" }
        let duration = end.timeIntervalSince(start)
        if duration < 60 {
            return "\(Int(duration))s"
        } else {
            return "\(Int(duration / 60))m \(Int(duration.truncatingRemainder(dividingBy: 60)))s"
        }
    }

    private func loadResultsForPlaybooks() {
        print("🔍 DEBUG: Recherche des logs d'épreuves...")

        do {
            let logFiles = try FileManager.default.contentsOfDirectory(atPath: sessionLogsPath)
                .filter { $0.hasSuffix(".log") }
                .map { "\(sessionLogsPath)/\($0)" }

            var newResults: [String: [EpreuveResultat]] = [:]

            for playbook in playbooks {
                let playbookBaseName = playbook.filename.replacingOccurrences(of: ".yaml", with: "").replacingOccurrences(of: ".yml", with: "")
                var results: [EpreuveResultat] = []

                for logFile in logFiles {
                    if let result = parseLogFile(at: logFile) {
                        let logFileName = result.logFileName

                        // Extraction du timestamp du playbook (ex: creer_fichier_1762891650.yaml)
                        let playbookTimestamp = extractPlaybookTimestamp(from: playbook.filename)

                        // Association par timestamp (méthode principale)
                        let hasTimestampMatch = playbookTimestamp != nil && logFileName.contains(playbookTimestamp!)

                        // Association par nom de base (méthode fallback)
                        let hasBaseMatch = logFileName.contains("_\(playbookBaseName).log")

                        print("📝 DEBUG: Log \(logFileName) - Playbook timestamp '\(playbookTimestamp ?? "nil")' - Match timestamp: \(hasTimestampMatch) - Match base: \(hasBaseMatch)")

                        if hasTimestampMatch || hasBaseMatch {
                            print("✅ DEBUG: Association log \(logFileName) avec playbook \(playbook.filename)")
                            results.append(result)
                        } else {
                            print("❌ DEBUG: Log \(logFileName) non associé")
                        }
                    }
                }

                newResults[playbook.filename] = results.sorted { $0.timestamp > $1.timestamp }
            }

            DispatchQueue.main.async {
                self.playbookResults = newResults
                print("🔍 DEBUG: Chargé \(newResults.values.flatMap { $0 }.count) résultats d'épreuves")
            }
        } catch {
            print("❌ DEBUG: Erreur lecture logs: \(error)")
        }
    }

    private func loadSelectedLog(_ logPath: String) {
        do {
            let content = try String(contentsOfFile: logPath, encoding: .utf8)
            selectedLogContent = content
            selectedLogPath = logPath
            selectedPlaybookPath = nil  // Déselectionner le playbook
            selectedPlaybookContent = ""
            print("📖 DEBUG: Chargé log: \(logPath)")
        } catch {
            print("❌ DEBUG: Erreur chargement log: \(error)")
            selectedLogContent = "Erreur lors du chargement du fichier: \(error.localizedDescription)"
        }
    }

    private func loadSelectedPlaybook(_ playbookPath: String) {
        do {
            let content = try String(contentsOfFile: playbookPath, encoding: .utf8)
            selectedPlaybookContent = content
            selectedPlaybookPath = playbookPath
            selectedLogPath = nil  // Déselectionner le log
            selectedLogContent = ""
            print("📖 DEBUG: Chargé playbook: \(playbookPath)")
        } catch {
            print("❌ DEBUG: Erreur chargement playbook: \(error)")
            selectedPlaybookContent = "Erreur lors du chargement du fichier: \(error.localizedDescription)"
        }
    }

    private func launchPlaybook(_ playbook: Playbook) {
        print("🚀 DEBUG: Lancement de l'épreuve: \(playbook.filename)")

        // Un seul script pour tous les formats
        let scriptPath = "~//moulinsart/projects/mono-cli/scripts/lancer_playbook.py"

        let process = Process()
        process.launchPath = "/bin/bash"
        process.arguments = [
            "-c",
            "osascript -e 'tell app \"Terminal\" to do script \"python3 \\\"\(scriptPath)\\\" \\\"\(playbook.path)\\\"\"'"
        ]

        do {
            try process.run()
            print("✅ DEBUG: Terminal lancé avec succès")

            // Programmer un rafraîchissement après 5 secondes pour laisser le temps à l'épreuve de se terminer
            DispatchQueue.main.asyncAfter(deadline: .now() + 5.0) {
                print("🔄 DEBUG: Rafraîchissement automatique après lancement")
                self.loadResultsForPlaybooks()
            }

            // Et un autre après 15 secondes au cas où l'épreuve prend plus de temps
            DispatchQueue.main.asyncAfter(deadline: .now() + 15.0) {
                print("🔄 DEBUG: Deuxième rafraîchissement automatique")
                self.loadResultsForPlaybooks()
            }

        } catch {
            print("❌ DEBUG: Erreur lors du lancement: \(error)")
        }
    }

    // MARK: - Fonctions de suppression

    private func cleanPlaybooks() {
        print("🗑️ DEBUG: Suppression de tous les playbooks")
        do {
            let fileManager = FileManager.default
            let files = try fileManager.contentsOfDirectory(atPath: playbooksPath)
            let yamlFiles = files.filter { $0.hasSuffix(".yaml") || $0.hasSuffix(".yml") }

            for file in yamlFiles {
                let fullPath = "\(playbooksPath)/\(file)"
                try fileManager.removeItem(atPath: fullPath)
                print("✅ DEBUG: Playbook supprimé: \(file)")
            }

            loadPlaybooks() // Refresh
            print("🎉 DEBUG: \(yamlFiles.count) playbooks supprimés")
        } catch {
            print("❌ DEBUG: Erreur suppression playbooks: \(error)")
        }
    }

    private func cleanSessions() {
        print("🗑️ DEBUG: Suppression de toutes les sessions")
        do {
            let fileManager = FileManager.default
            let files = try fileManager.contentsOfDirectory(atPath: sessionLogsPath)
            let logFiles = files.filter { $0.hasSuffix(".log") }

            for file in logFiles {
                let fullPath = "\(sessionLogsPath)/\(file)"
                try fileManager.removeItem(atPath: fullPath)
                print("✅ DEBUG: Session supprimée: \(file)")
            }

            loadResultsForPlaybooks() // Refresh
            print("🎉 DEBUG: \(logFiles.count) sessions supprimées")
        } catch {
            print("❌ DEBUG: Erreur suppression sessions: \(error)")
        }
    }

    private func cleanAll() {
        print("🗑️ DEBUG: Suppression de TOUTES les données")
        cleanPlaybooks()
        cleanSessions()

        // Reset des états
        selectedLogPath = nil
        selectedLogContent = ""
        selectedPlaybookPath = nil
        selectedPlaybookContent = ""
        playbookResults = [:]
        expandedPlaybooks = []

        print("🎉 DEBUG: Toutes les données supprimées")
    }

    private func deleteIndividualPlaybook(_ playbook: Playbook) {
        print("🗑️ DEBUG: Suppression du playbook: \(playbook.filename)")
        do {
            let fileManager = FileManager.default
            try fileManager.removeItem(atPath: playbook.path)
            print("✅ DEBUG: Playbook supprimé: \(playbook.filename)")

            // Supprimer de la liste locale et mettre à jour l'UI
            if let index = playbooks.firstIndex(where: { $0.id == playbook.id }) {
                playbooks.remove(at: index)
            }

            // Supprimer les résultats associés
            playbookResults.removeValue(forKey: playbook.filename)

            // Si c'était le playbook expandé, le fermer
            expandedPlaybooks.remove(playbook.filename)

            // Si c'était le playbook sélectionné, le désélectionner
            if selectedPlaybookPath == playbook.path {
                selectedPlaybookPath = nil
                selectedPlaybookContent = ""
            }

            print("🎉 DEBUG: Playbook supprimé avec succès")
        } catch {
            print("❌ DEBUG: Erreur suppression playbook: \(error)")
        }
    }

    private func deleteIndividualSession(_ result: EpreuveResultat) {
        print("🗑️ DEBUG: Suppression de la session: \(result.logFileName)")
        do {
            let fileManager = FileManager.default
            try fileManager.removeItem(atPath: result.logPath)
            print("✅ DEBUG: Session supprimée: \(result.logFileName)")

            // Recharger les résultats pour mettre à jour l'UI
            loadResultsForPlaybooks()

            // Si c'était le log sélectionné, le désélectionner
            if selectedLogPath == result.logPath {
                selectedLogPath = nil
                selectedLogContent = ""
            }

            print("🎉 DEBUG: Session supprimée avec succès")
        } catch {
            print("❌ DEBUG: Erreur suppression session: \(error)")
        }
    }
}

// MARK: - Modèles de données

struct Playbook: Identifiable, Hashable {
    let id = UUID()
    let filename: String
    let path: String
    let modificationDate: Date

    var displayName: String {
        filename.replacingOccurrences(of: ".yaml", with: "")
               .replacingOccurrences(of: ".yml", with: "")
               .replacingOccurrences(of: "_", with: " ")
               .capitalized
    }
}

// MARK: - Vues auxiliaires


struct PlaybookRowView: View {
    let playbook: Playbook
    let onLaunch: () -> Void
    let onDelete: () -> Void

    var body: some View {
        HStack(spacing: 12) {
            Image(systemName: "doc.text")
                .font(.system(size: 20))
                .foregroundColor(.blue)
                .frame(width: 24)

            VStack(alignment: .leading, spacing: 2) {
                Text(playbook.displayName)
                    .font(.body)
                    .fontWeight(.medium)

                Text("Modifiée: \(formatDate(playbook.modificationDate))")
                    .font(.caption2)
                    .foregroundColor(.secondary)
            }

            Spacer()

            HStack(spacing: 8) {
                Button(action: onDelete) {
                    Image(systemName: "trash")
                        .font(.caption)
                        .foregroundColor(.red)
                        .padding(6)
                        .background(Color(.controlBackgroundColor))
                        .cornerRadius(6)
                }
                .buttonStyle(PlainButtonStyle())
                .help("Supprimer ce playbook")

                Button(action: onLaunch) {
                    HStack(spacing: 6) {
                        Image(systemName: "play.circle.fill")
                        Text("Lancer l'Épreuve")
                    }
                    .font(.caption)
                    .padding(.horizontal, 12)
                    .padding(.vertical, 6)
                    .background(Color.orange)
                    .foregroundColor(.white)
                    .cornerRadius(8)
                }
                .buttonStyle(PlainButtonStyle())
            }
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .background(Color(.controlBackgroundColor))
        .cornerRadius(8)
    }

    private func formatDate(_ date: Date) -> String {
        let formatter = DateFormatter()
        formatter.dateStyle = .short
        formatter.timeStyle = .short
        return formatter.string(from: date)
    }
}

struct ExpandablePlaybookRowView: View {
    let playbook: Playbook
    let results: [EpreuveResultat]
    let isExpanded: Bool
    let selectedLogPath: String?
    let selectedPlaybookPath: String?
    let onToggleExpand: () -> Void
    let onLaunch: () -> Void
    let onSelectLog: (String) -> Void
    let onSelectPlaybook: (String) -> Void
    let onDelete: () -> Void
    let onDeleteResult: (EpreuveResultat) -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            // 📋 Header du playbook (toujours visible)
            HStack(spacing: 12) {
                // Icône d'expansion avec indicateur de contenu
                Button(action: onToggleExpand) {
                    HStack(spacing: 10) {
                        // Zone d'expansion principale
                        HStack(spacing: 8) {
                            Image(systemName: isExpanded ? "chevron.down.circle.fill" : "chevron.right.circle.fill")
                                .font(.title3)
                                .foregroundColor(results.isEmpty ? .secondary : .blue)

                            VStack(alignment: .leading, spacing: 3) {
                                // Nom du playbook avec icône - cliquable pour voir le contenu
                                Button(action: { onSelectPlaybook(playbook.path) }) {
                                    HStack(spacing: 6) {
                                        Image(systemName: "scroll.fill")
                                            .font(.caption)
                                            .foregroundColor(.orange)

                                        Text(playbook.displayName)
                                            .font(.system(.body, design: .default, weight: .semibold))
                                            .foregroundColor(selectedPlaybookPath == playbook.path ? .orange : .primary)
                                            .underline(selectedPlaybookPath == playbook.path)
                                    }
                                }
                                .buttonStyle(PlainButtonStyle())
                                .help("Cliquer pour voir le contenu YAML du playbook")

                                // Métadonnées avec mapping visuel amélioré
                                HStack(spacing: 16) {
                                    Label("Modifié \(formatDate(playbook.modificationDate))", systemImage: "clock")
                                        .font(.caption2)
                                        .foregroundColor(.secondary)

                                    if !results.isEmpty {
                                        Label("\(results.count) session\(results.count > 1 ? "s" : "")",
                                              systemImage: "list.bullet.below.rectangle")
                                            .font(.caption2)
                                            .foregroundColor(.blue)
                                            .fontWeight(.medium)
                                    }
                                }
                            }
                        }

                        Spacer()
                    }
                }
                .buttonStyle(PlainButtonStyle())

                // Actions avec organisation visuelle améliorée
                HStack(spacing: 8) {
                    // Bouton supprimer (plus discret)
                    Button(action: onDelete) {
                        Image(systemName: "trash.circle")
                            .font(.title3)
                            .foregroundColor(.red)
                            .opacity(0.7)
                    }
                    .buttonStyle(PlainButtonStyle())
                    .help("Supprimer ce playbook")

                    // Bouton lancer épreuve (plus proéminent)
                    Button(action: onLaunch) {
                        HStack(spacing: 5) {
                            Image(systemName: "play.circle.fill")
                                .font(.caption)
                            Text("Lancer")
                                .font(.caption)
                                .fontWeight(.medium)
                        }
                        .padding(.horizontal, 14)
                        .padding(.vertical, 7)
                        .background(
                            LinearGradient(
                                colors: [Color.green, Color.green.opacity(0.8)],
                                startPoint: .topLeading,
                                endPoint: .bottomTrailing
                            )
                        )
                        .foregroundColor(.white)
                        .cornerRadius(12)
                    }
                    .buttonStyle(PlainButtonStyle())
                }
            }

            // 🔗 Section extensible avec mapping visuel hiérarchique
            if isExpanded {
                VStack(alignment: .leading, spacing: 0) {
                    // Ligne de connexion visuelle
                    HStack {
                        Rectangle()
                            .fill(Color.blue.opacity(0.3))
                            .frame(width: 2, height: 12)
                            .padding(.leading, 16)

                        Spacer()
                    }

                    // Zone des sessions avec indentation et cadre visuel
                    VStack(alignment: .leading, spacing: 10) {
                        // En-tête de la section sessions
                        HStack {
                            // Ligne de branchement
                            HStack(spacing: 0) {
                                Rectangle()
                                    .fill(Color.blue.opacity(0.3))
                                    .frame(width: 2, height: 1)
                                    .padding(.leading, 16)

                                Rectangle()
                                    .fill(Color.blue.opacity(0.3))
                                    .frame(width: 12, height: 1)

                                Circle()
                                    .fill(Color.blue.opacity(0.6))
                                    .frame(width: 4, height: 4)
                            }

                            Label("Sessions d'exécution", systemImage: "folder.badge.gearshape")
                                .font(.caption)
                                .foregroundColor(.blue)
                                .fontWeight(.medium)
                                .padding(.leading, 4)

                            Spacer()
                        }

                        // Contenu des sessions avec indentation renforcée
                        if results.isEmpty {
                            HStack {
                                // Ligne de connexion pour l'état vide
                                Rectangle()
                                    .fill(Color.secondary.opacity(0.2))
                                    .frame(width: 2, height: 20)
                                    .padding(.leading, 16)

                                HStack(spacing: 8) {
                                    Rectangle()
                                        .fill(Color.secondary.opacity(0.2))
                                        .frame(width: 12, height: 1)

                                    Image(systemName: "clock.badge.questionmark")
                                        .foregroundColor(.secondary)
                                        .font(.caption)

                                    Text("Aucune session encore")
                                        .font(.caption)
                                        .foregroundColor(.secondary)
                                        .italic()
                                }
                            }
                            .padding(.vertical, 8)
                        } else {
                            // Sessions avec connexions visuelles
                            SessionListView(
                                results: results,
                                selectedLogPath: selectedLogPath,
                                onSelectLog: onSelectLog,
                                onDeleteResult: onDeleteResult
                            )
                        }
                    }
                    .padding(.leading, 0)
                    .padding(.trailing, 8)
                    .padding(.bottom, 12)
                }
            }
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 10)
        .background(Color(.controlBackgroundColor).opacity(0.6))
        .overlay(
            RoundedRectangle(cornerRadius: 12)
                .stroke(Color.gray.opacity(0.3), lineWidth: 0.5)
        )
    }

    private func formatDate(_ date: Date) -> String {
        let formatter = DateFormatter()
        formatter.dateStyle = .short
        formatter.timeStyle = .short
        return formatter.string(from: date)
    }

    private func formatTime(_ date: Date) -> String {
        let formatter = DateFormatter()
        formatter.timeStyle = .short
        return formatter.string(from: date)
    }

}

struct PlaybookCreatorView: View {
    let playbooksPath: String
    let onClose: () -> Void

    @State private var chatMessages: [ChatMessage] = []
    @State private var currentInput = ""
    @State private var isGenerating = false

    var body: some View {
        VStack(spacing: 0) {
            // Header de la zone de création
            HStack {
                Text("🧙‍♂️ Maître des Playbooks")
                    .font(.headline)
                    .foregroundColor(.primary)

                Spacer()

                Button("Fermer") {
                    onClose()
                }
                .buttonStyle(PlainButtonStyle())
            }
            .padding()
            .background(Color(.controlBackgroundColor))

            Divider()

            // Zone de chat
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 12) {
                    ForEach(chatMessages) { message in
                        ChatMessageView(message: message, playbooksPath: playbooksPath, onSave: {
                            onClose()
                        })
                    }
                }
                .padding()
            }

            Divider()

            // Zone de saisie
            HStack(spacing: 12) {
                TextField("Décrivez l'épreuve que vous voulez créer...", text: $currentInput)
                    .textFieldStyle(RoundedBorderTextFieldStyle())
                    .disabled(isGenerating)

                Button(action: sendMessage) {
                    if isGenerating {
                        ProgressView()
                            .scaleEffect(0.8)
                    } else {
                        Image(systemName: "paperplane.fill")
                    }
                }
                .disabled(currentInput.isEmpty || isGenerating)
                .buttonStyle(PlainButtonStyle())
            }
            .padding()
        }
        .onAppear {
            // Message d'accueil
            chatMessages.append(ChatMessage(
                content: "Bonjour ! Je suis le Maître des Playbooks. Décrivez-moi l'épreuve que vous souhaitez créer et je générerai le fichier YAML correspondant.",
                isUser: false,
                timestamp: Date()
            ))
        }
    }

    private func sendMessage() {
        let userMessage = currentInput
        currentInput = ""

        // Ajouter le message utilisateur
        chatMessages.append(ChatMessage(
            content: userMessage,
            isUser: true,
            timestamp: Date()
        ))

        // Simuler la génération (à remplacer par l'appel à GPT-5)
        isGenerating = true

        DispatchQueue.main.asyncAfter(deadline: .now() + 2) {
            let yamlContent = generatePlaybookYAML(from: userMessage)

            chatMessages.append(ChatMessage(
                content: yamlContent,
                isUser: false,
                timestamp: Date(),
                isPlaybook: true
            ))

            isGenerating = false
        }
    }

    private func generatePlaybookYAML(from description: String) -> String {
        print("🧙‍♂️ DEBUG: Génération playbook via OpenAI pour: \(description)")

        let process = Process()
        process.launchPath = "/usr/bin/python3"
        process.arguments = [
            "~//moulinsart/projects/mono-cli/scripts/playbook_generator.py",
            description
        ]

        let pipe = Pipe()
        process.standardOutput = pipe

        do {
            try process.run()
            process.waitUntilExit()

            let data = pipe.fileHandleForReading.readDataToEndOfFile()
            let output = String(data: data, encoding: .utf8) ?? ""

            print("🧙‍♂️ DEBUG: Sortie du générateur: \(output.prefix(200))...")

            // Extraire le YAML de la sortie
            if output.contains("PLAYBOOK GÉNÉRÉ:"),
               let yamlContent = extractYAMLFromOutput(output) {
                print("✅ DEBUG: YAML extrait avec succès")
                return yamlContent
            } else {
                print("⚠️ DEBUG: Extraction YAML échouée, utilisation fallback")
                return createFallbackYAML(description: description)
            }

        } catch {
            print("❌ DEBUG: Erreur exécution générateur: \(error)")
            return createFallbackYAML(description: description)
        }
    }

    private func extractYAMLFromOutput(_ output: String) -> String? {
        // Chercher le contenu entre les lignes de "="
        let lines = output.components(separatedBy: .newlines)
        var inYAML = false
        var yamlLines: [String] = []

        for line in lines {
            if line.contains("PLAYBOOK GÉNÉRÉ:") {
                inYAML = true
                continue
            }
            if line.contains("===========") && inYAML {
                break
            }
            if inYAML && !line.contains("===========") {
                yamlLines.append(line)
            }
        }

        let yaml = yamlLines.joined(separator: "\n").trimmingCharacters(in: .whitespacesAndNewlines)
        return yaml.isEmpty ? nil : yaml
    }

    private func createFallbackYAML(description: String) -> String {
        return """
name: "Épreuve: \(description)"
description: "\(description)"
version: "1.0"
difficulty: "débutant"
duration_minutes: 15

tasks:
  - name: "Initialisation"
    action: "shell"
    command: "echo '🎯 Début de l\\'épreuve: \(description)'"
    timeout: 10
    description: "Message de début d'épreuve"

  - name: "Tâche principale"
    action: "shell"
    command: "echo 'Exécutez vos commandes pour: \(description)'"
    timeout: 30
    description: "Étape principale de l'épreuve"

  - name: "Validation finale"
    action: "shell"
    command: "echo '✅ Épreuve terminée !'"
    timeout: 10
    description: "Confirmation de réussite"

success_criteria:
  - "Toutes les étapes exécutées sans erreur"

learning_objectives:
  - "Comprendre les concepts de: \(description)"
"""
    }
}

struct ChatMessage: Identifiable {
    let id = UUID()
    let content: String
    let isUser: Bool
    let timestamp: Date
    let isPlaybook: Bool

    init(content: String, isUser: Bool, timestamp: Date, isPlaybook: Bool = false) {
        self.content = content
        self.isUser = isUser
        self.timestamp = timestamp
        self.isPlaybook = isPlaybook
    }
}

struct ChatMessageView: View {
    let message: ChatMessage
    let playbooksPath: String
    let onSave: () -> Void

    var body: some View {
        HStack(alignment: .top, spacing: 8) {
            if !message.isUser {
                Image(systemName: "person.circle.fill")
                    .foregroundColor(.blue)
                    .font(.title2)
            }

            VStack(alignment: message.isUser ? .trailing : .leading, spacing: 4) {
                if message.isPlaybook {
                    VStack(alignment: .leading, spacing: 8) {
                        Text("Voici le playbook généré :")
                            .font(.caption)
                            .foregroundColor(.secondary)

                        Text(message.content)
                            .font(.system(.body, design: .monospaced))
                            .textSelection(.enabled)
                            .padding()
                            .background(Color(.controlBackgroundColor))
                            .cornerRadius(8)

                        Button(action: savePlaybook) {
                            HStack {
                                Image(systemName: "square.and.arrow.down")
                                Text("Enregistrer le Playbook")
                            }
                            .padding(.horizontal, 12)
                            .padding(.vertical, 6)
                            .background(Color.green)
                            .foregroundColor(.white)
                            .cornerRadius(8)
                        }
                        .buttonStyle(PlainButtonStyle())
                    }
                } else {
                    Text(message.content)
                        .padding()
                        .background(message.isUser ? Color.blue.opacity(0.1) : Color.gray.opacity(0.1))
                        .cornerRadius(12)
                }

                Text(formatTime(message.timestamp))
                    .font(.caption2)
                    .foregroundColor(.secondary)
            }

            if message.isUser {
                Image(systemName: "person.circle.fill")
                    .foregroundColor(.green)
                    .font(.title2)
            }
        }
    }

    private func savePlaybook() {
        let intelligentFilename = generateIntelligentFilename(from: message.content)
        let filepath = "\(playbooksPath)/\(intelligentFilename)"

        do {
            try message.content.write(toFile: filepath, atomically: true, encoding: .utf8)
            print("✅ DEBUG: Playbook sauvegardé: \(filepath)")
            onSave()
        } catch {
            print("❌ DEBUG: Erreur sauvegarde playbook: \(error)")
        }
    }

    private func generateIntelligentFilename(from yamlContent: String) -> String {
        let lines = yamlContent.components(separatedBy: .newlines)

        // Chercher le nom dans le YAML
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
                    .lowercased()
                    .replacingOccurrences(of: " ", with: "_")
                    .replacingOccurrences(of: "[^a-zA-Z0-9_-]", with: "", options: .regularExpression)
                    .prefix(25) // Limiter à 25 caractères

                if !cleaned.isEmpty && cleaned.count > 3 {
                    let timestamp = Int(Date().timeIntervalSince1970)
                    return "\(cleaned)_\(timestamp).yaml"
                }
            }
        }

        // Fallback: analyser le contenu
        let content = yamlContent.lowercased()
        let timestamp = Int(Date().timeIntervalSince1970)

        if content.contains("calculator") || content.contains("calculatrice") {
            return "calculator_exercise_\(timestamp).yaml"
        } else if content.contains("python") {
            return "python_exercise_\(timestamp).yaml"
        } else if content.contains("git") {
            return "git_exercise_\(timestamp).yaml"
        } else if content.contains("flask") || content.contains("web") {
            return "web_exercise_\(timestamp).yaml"
        } else if content.contains("database") || content.contains("sql") {
            return "database_exercise_\(timestamp).yaml"
        }

        return "custom_exercise_\(timestamp).yaml"
    }

    private func formatTime(_ date: Date) -> String {
        let formatter = DateFormatter()
        formatter.timeStyle = .short
        return formatter.string(from: date)
    }
}

// MARK: - Composants additionnels pour l'amélioration visuelle

struct StatusBadgeCompact: View {
    let status: EpreuveStatus

    var body: some View {
        Text(status.displayText)
            .font(.caption2)
            .fontWeight(.bold)
            .padding(.horizontal, 5)
            .padding(.vertical, 2)
            .background(status.color.opacity(0.15))
            .foregroundColor(status.color)
            .cornerRadius(4)
    }
}

struct SessionListView: View {
    let results: [EpreuveResultat]
    let selectedLogPath: String?
    let onSelectLog: (String) -> Void
    let onDeleteResult: (EpreuveResultat) -> Void

    var body: some View {
        VStack(spacing: 4) {
            ForEach(Array(results.enumerated()), id: \.element.id) { index, result in
                SessionRowView(
                    result: result,
                    index: index,
                    totalCount: results.count,
                    selectedLogPath: selectedLogPath,
                    onSelectLog: onSelectLog,
                    onDeleteResult: onDeleteResult
                )
            }
        }
    }
}

struct SessionRowView: View {
    let result: EpreuveResultat
    let index: Int
    let totalCount: Int
    let selectedLogPath: String?
    let onSelectLog: (String) -> Void
    let onDeleteResult: (EpreuveResultat) -> Void

    var body: some View {
        HStack(alignment: .top, spacing: 0) {
            // Ligne de connexion verticale continue
            SessionConnectionLineView(index: index, totalCount: totalCount, status: result.status)

            // Contenu de la session
            SessionContentView(
                result: result,
                selectedLogPath: selectedLogPath,
                onSelectLog: onSelectLog
            )

            // Actions de session
            SessionActionsView(
                result: result,
                onSelectLog: onSelectLog,
                onDeleteResult: onDeleteResult
            )
        }
    }
}

struct SessionConnectionLineView: View {
    let index: Int
    let totalCount: Int
    let status: EpreuveStatus

    var body: some View {
        VStack(spacing: 0) {
            if index > 0 {
                Rectangle()
                    .fill(Color.blue.opacity(0.2))
                    .frame(width: 2, height: 2)
                    .padding(.leading, 16)
            }

            HStack(spacing: 0) {
                Rectangle()
                    .fill(Color.blue.opacity(0.3))
                    .frame(width: 2, height: 1)
                    .padding(.leading, 16)

                Rectangle()
                    .fill(Color.blue.opacity(0.3))
                    .frame(width: 12, height: 1)

                Circle()
                    .fill(status.color)
                    .frame(width: 6, height: 6)
            }

            if index < totalCount - 1 {
                Rectangle()
                    .fill(Color.blue.opacity(0.2))
                    .frame(width: 2, height: 6)
                    .padding(.leading, 16)
            }
        }
    }
}

struct SessionContentView: View {
    let result: EpreuveResultat
    let selectedLogPath: String?
    let onSelectLog: (String) -> Void

    private func formatTime(_ date: Date) -> String {
        let formatter = DateFormatter()
        formatter.timeStyle = .short
        return formatter.string(from: date)
    }

    var body: some View {
        Button(action: { onSelectLog(result.logPath) }) {
            HStack(spacing: 10) {
                VStack(alignment: .leading, spacing: 3) {
                    HStack(spacing: 6) {
                        Text(result.logFileName)
                            .font(.caption)
                            .fontWeight(.medium)
                            .foregroundColor(.primary)

                        StatusBadgeCompact(status: result.status)
                    }

                    HStack(spacing: 12) {
                        Label("\(Int(result.successRate * 100))%", systemImage: "percent")
                            .font(.caption2)
                            .foregroundColor(result.status.color)

                        Label(result.duration, systemImage: "timer")
                            .font(.caption2)
                            .foregroundColor(.secondary)

                        Label("\(result.successfulSteps)/\(result.stepCount)", systemImage: "checkmark.circle")
                            .font(.caption2)
                            .foregroundColor(.secondary)

                        Spacer()

                        Text(formatTime(result.timestamp))
                            .font(.caption2)
                            .foregroundColor(.secondary)
                    }
                }

                Spacer()
            }
            .padding(.horizontal, 10)
            .padding(.vertical, 8)
            .background(
                selectedLogPath == result.logPath
                    ? Color.blue.opacity(0.15)
                    : Color(.controlBackgroundColor).opacity(0.8)
            )
            .overlay(
                RoundedRectangle(cornerRadius: 8)
                    .stroke(
                        selectedLogPath == result.logPath
                            ? Color.blue.opacity(0.4)
                            : Color.clear,
                        lineWidth: 1
                    )
            )
        }
        .buttonStyle(PlainButtonStyle())
        .padding(.leading, 6)
    }
}

struct SessionActionsView: View {
    let result: EpreuveResultat
    let onSelectLog: (String) -> Void
    let onDeleteResult: (EpreuveResultat) -> Void

    var body: some View {
        VStack(spacing: 4) {
            Button(action: { onDeleteResult(result) }) {
                Image(systemName: "trash.circle")
                    .font(.caption)
                    .foregroundColor(.red)
                    .opacity(0.7)
            }
            .buttonStyle(PlainButtonStyle())
            .help("Supprimer cette session")

            Button(action: { onSelectLog(result.logPath) }) {
                Image(systemName: "doc.text.magnifyingglass")
                    .font(.caption)
                    .foregroundColor(.blue)
            }
            .buttonStyle(PlainButtonStyle())
            .help("Voir les détails")
        }
        .padding(.leading, 8)
    }
}