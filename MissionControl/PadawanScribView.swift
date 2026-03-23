import SwiftUI
import Foundation
import SQLite3

struct PadawanScribView: View {
    @State private var scribStatus = "Arrêté"
    @State private var lastAnalysis = "Aucune analyse"
    @State private var processedSessions: [ProcessedSession] = []
    @State private var isScribRunning = false
    @State private var scribProcess: Process?
    @State private var lastRefresh = Date()

    var body: some View {
        VStack(spacing: 0) {
            // Header avec contrôles
            HStack {
                Label("📝 Padawan Scrib", systemImage: "doc.text.magnifyingglass")
                    .font(.title2)
                    .fontWeight(.bold)

                Spacer()

                // Status du Scrib
                HStack {
                    Circle()
                        .fill(isScribRunning ? .green : .red)
                        .frame(width: 8, height: 8)
                    Text(scribStatus)
                        .font(.caption)
                        .foregroundColor(.secondary)
                }

                // Bouton Start/Stop
                Button(action: toggleScrib) {
                    HStack {
                        Image(systemName: isScribRunning ? "stop.fill" : "play.fill")
                        Text(isScribRunning ? "Arrêter" : "Démarrer")
                    }
                    .foregroundColor(.white)
                    .padding(.horizontal, 12)
                    .padding(.vertical, 6)
                    .background(isScribRunning ? Color.red : Color.green)
                    .cornerRadius(8)
                }
                .buttonStyle(.plain)

                // Bouton refresh
                Button(action: refreshData) {
                    HStack {
                        Image(systemName: "arrow.clockwise")
                        Text("Rafraîchir")
                    }
                    .font(.caption)
                    .padding(.horizontal, 8)
                    .padding(.vertical, 4)
                    .background(Color.blue.opacity(0.1))
                    .cornerRadius(6)
                }
                .buttonStyle(.plain)

                Text("Dernière maj: \(formatTime(lastRefresh))")
                    .font(.caption2)
                    .foregroundColor(.secondary)
            }
            .padding()
            .background(Color(.controlBackgroundColor))

            Divider()

            HSplitView {
                // Colonne gauche - Configuration Scrib
                VStack(alignment: .leading, spacing: 16) {
                    GroupBox(label: Label("Configuration", systemImage: "gearshape.fill")) {
                        VStack(alignment: .leading, spacing: 8) {
                            HStack {
                                Text("Mode:")
                                    .fontWeight(.medium)
                                Text("Surveillance automatique")
                                    .font(.caption)
                                    .foregroundColor(.secondary)
                            }

                            HStack {
                                Text("Fréquence:")
                                    .fontWeight(.medium)
                                Text("10 secondes")
                                    .font(.caption)
                                    .foregroundColor(.secondary)
                            }

                            HStack {
                                Text("Base de données:")
                                    .fontWeight(.medium)
                                Text("monocli.db")
                                    .font(.caption)
                                    .foregroundColor(.secondary)
                            }
                        }
                        .padding(.vertical, 4)
                    }

                    GroupBox(label: Label("Statistiques", systemImage: "chart.bar.fill")) {
                        VStack(alignment: .leading, spacing: 4) {
                            Text("Sessions analysées: \(processedSessions.count)")
                                .font(.caption)
                            Text("Dernière analyse: \(lastAnalysis)")
                                .font(.caption)
                                .foregroundColor(.secondary)
                        }
                        .padding(.vertical, 4)
                    }

                    Spacer()
                }
                .frame(minWidth: 300)
                .padding()

                // Colonne droite - Sessions analysées
                VStack(alignment: .leading, spacing: 0) {
                    HStack {
                        Text("Sessions Analysées")
                            .font(.headline)
                        Spacer()
                        Text("\(processedSessions.count) entrées")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                    .padding()

                    List(processedSessions) { session in
                        VStack(alignment: .leading, spacing: 4) {
                            HStack {
                                Text(session.filename)
                                    .font(.system(.body, design: .monospaced))
                                    .fontWeight(.medium)
                                Spacer()
                                Text(formatTime(session.processedAt))
                                    .font(.caption2)
                                    .foregroundColor(.secondary)
                            }

                            HStack {
                                Text("Interactions: \(session.interactions)")
                                    .font(.caption)
                                    .padding(.horizontal, 6)
                                    .padding(.vertical, 2)
                                    .background(Color.blue.opacity(0.1))
                                    .cornerRadius(4)

                                Text("Patterns: \(session.patterns)")
                                    .font(.caption)
                                    .padding(.horizontal, 6)
                                    .padding(.vertical, 2)
                                    .background(Color.green.opacity(0.1))
                                    .cornerRadius(4)

                                if !session.topCommand.isEmpty {
                                    Text("Top: \(session.topCommand)")
                                        .font(.caption)
                                        .padding(.horizontal, 6)
                                        .padding(.vertical, 2)
                                        .background(Color.orange.opacity(0.1))
                                        .cornerRadius(4)
                                }

                                Spacer()
                            }

                            Text("→ Stratégie sauvée: \(session.strategyName)")
                                .font(.caption2)
                                .foregroundColor(.secondary)
                        }
                        .padding(.vertical, 2)
                    }
                    .listStyle(PlainListStyle())
                }
                .frame(minWidth: 500)
            }
        }
        .onAppear(perform: refreshData)
    }

    // MARK: - Actions
    private func toggleScrib() {
        if isScribRunning {
            stopScrib()
        } else {
            startScrib()
        }
    }

    private func startScrib() {
        scribProcess = Process()
        scribProcess?.executableURL = URL(fileURLWithPath: "/usr/bin/python3")
        scribProcess?.arguments = ["~//moulinsart/projects/mono-cli/mono/agents/scribe.py"]
        scribProcess?.currentDirectoryURL = URL(fileURLWithPath: "~//moulinsart/projects/mono-cli")

        do {
            try scribProcess?.run()
            isScribRunning = true
            scribStatus = "En cours - surveillance active"
        } catch {
            scribStatus = "Erreur démarrage: \(error.localizedDescription)"
        }
    }

    private func stopScrib() {
        scribProcess?.terminate()
        scribProcess = nil
        isScribRunning = false
        scribStatus = "Arrêté"
    }

    private func refreshData() {
        loadProcessedSessions()
        lastRefresh = Date()
    }

    private func loadProcessedSessions() {
        // Charger les sessions analysées depuis la DB
        let dbPath = "~//moulinsart/projects/mono-cli/monocli.db"
        var sessions: [ProcessedSession] = []

        // SQLite direct pour récupérer les stratégies créées par le Scrib
        let sql = "SELECT name, objective, created_at FROM strategies WHERE name LIKE 'Session-%' ORDER BY created_at DESC LIMIT 50"

        if let db = openDatabase(path: dbPath) {
            var statement: OpaquePointer?
            if sqlite3_prepare_v2(db, sql, -1, &statement, nil) == SQLITE_OK {
                while sqlite3_step(statement) == SQLITE_ROW {
                    let name = sqlite3_column_text(statement, 0) != nil ? String(cString: sqlite3_column_text(statement, 0)) : "Session inconnue"
                    let objective = sqlite3_column_text(statement, 1) != nil ? String(cString: sqlite3_column_text(statement, 1)) : ""
                    let createdAtText = sqlite3_column_text(statement, 2) != nil ? String(cString: sqlite3_column_text(statement, 2)) : ""

                    let createdAt = ISO8601DateFormatter().date(from: createdAtText) ?? Date()

                    // Extraire info de l'objective
                    let interactions = extractNumberFromText(objective, keyword: "interactions") ?? 0
                    let patterns = extractNumberFromText(objective, keyword: "patterns") ?? 0
                    let topCommand = extractCommandFromObjective(objective)

                    sessions.append(ProcessedSession(
                        filename: name.replacingOccurrences(of: "Session-", with: "session_") + ".log",
                        strategyName: name,
                        interactions: interactions,
                        patterns: patterns,
                        topCommand: topCommand,
                        processedAt: createdAt
                    ))
                }
            }
            sqlite3_finalize(statement)
            sqlite3_close(db)
        }

        self.processedSessions = sessions
        if !sessions.isEmpty {
            lastAnalysis = formatTime(sessions.first!.processedAt)
        }
    }

    private func openDatabase(path: String) -> OpaquePointer? {
        var db: OpaquePointer?
        if sqlite3_open(path, &db) == SQLITE_OK {
            return db
        } else {
            print("Erreur ouverture DB: \(String(cString: sqlite3_errmsg(db)))")
            return nil
        }
    }

    private func extractNumberFromText(_ text: String, keyword: String) -> Int? {
        // Logique simple pour extraire des nombres du texte d'objective
        return nil
    }

    private func extractCommandFromObjective(_ objective: String) -> String {
        // Extraire la commande principale de l'objective
        if objective.contains("Interaction utilisateur:") {
            let parts = objective.components(separatedBy: "Interaction utilisateur:")
            if parts.count > 1 {
                return String(parts[1].prefix(20)).trimmingCharacters(in: .whitespaces)
            }
        }
        return ""
    }

    private func formatTime(_ date: Date) -> String {
        let formatter = DateFormatter()
        formatter.timeStyle = .short
        return formatter.string(from: date)
    }
}

// MARK: - Modèles de données
struct ProcessedSession: Identifiable {
    let id = UUID()
    let filename: String
    let strategyName: String
    let interactions: Int
    let patterns: Int
    let topCommand: String
    let processedAt: Date
}