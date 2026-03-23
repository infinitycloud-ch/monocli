import SwiftUI
import Foundation

struct MemoryEpisodicView: View {
    @State private var sessionLogs: [SessionLog] = []
    @State private var selectedLog: SessionLog?
    @State private var logContent: String = ""
    @State private var lastRefresh = Date()
    @State private var showingDeleteAlert = false
    @State private var logToDelete: SessionLog?

    var body: some View {
        VStack(spacing: 0) {
            // Header
            HStack {
                Label("Explorateur de Sessions", systemImage: "doc.text.magnifyingglass")
                    .font(.headline)
                    .foregroundColor(.primary)

                Spacer()

                // Bouton de rafraîchissement
                Button(action: loadSessionLogs) {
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

                Text("Dernière maj: \(formatTime(lastRefresh))")
                    .font(.caption2)
                    .foregroundColor(.secondary)
            }
            .padding()
            .background(Color(.controlBackgroundColor))

            Divider()

            HSplitView {
                // Liste des sessions
                VStack(alignment: .leading, spacing: 0) {
                    Text("Sessions Disponibles")
                        .font(.caption)
                        .foregroundColor(.secondary)
                        .padding(.horizontal)
                        .padding(.top, 8)

                    List(sessionLogs, id: \.filename) { log in
                        HStack {
                            VStack(alignment: .leading, spacing: 2) {
                                Text(log.displayName)
                                    .font(.system(.body, design: .monospaced))
                                    .foregroundColor(selectedLog?.filename == log.filename ? .white : .primary)
                                Text("Modifiée: \(formatTime(log.modificationDate))")
                                    .font(.caption2)
                                    .foregroundColor(.secondary)
                            }
                            .padding(.vertical, 2)

                            Spacer()

                            Button(action: {
                                logToDelete = log
                                showingDeleteAlert = true
                            }) {
                                Image(systemName: "trash")
                                    .foregroundColor(.red)
                                    .font(.caption)
                            }
                            .buttonStyle(PlainButtonStyle())
                        }
                        .padding(.horizontal, 8)
                        .padding(.vertical, 4)
                        .background(selectedLog?.filename == log.filename ? Color.blue : Color.clear)
                        .cornerRadius(6)
                        .contentShape(Rectangle())
                        .onTapGesture {
                            print("🖱️ DEBUG: Tap gesture sur log: \(log.filename)")
                            selectedLog = log
                            loadLogContent(for: log)
                        }
                    }
                    .listStyle(PlainListStyle())
                }
                .frame(minWidth: 250)

                // Contenu de la session sélectionnée
                VStack(alignment: .leading, spacing: 0) {
                    if let selectedLog = selectedLog {
                        Text("Contenu de: \(selectedLog.displayName)")
                            .font(.caption)
                            .foregroundColor(.secondary)
                            .padding(.horizontal)
                            .padding(.top, 8)

                        ScrollView {
                            Text(logContent.isEmpty ? "⏳ Chargement..." : logContent)
                                .font(.system(.body, design: .monospaced))
                                .textSelection(.enabled)
                                .padding()
                                .frame(maxWidth: .infinity, alignment: .leading)
                        }
                        .onAppear {
                            print("📖 DEBUG: Vue contenu affichée pour: \(selectedLog.filename)")
                            print("📖 DEBUG: Contenu actuel: \(logContent.count) caractères")
                        }
                    } else {
                        VStack {
                            Image(systemName: "doc.text")
                                .font(.system(size: 48))
                                .foregroundColor(.secondary)
                            Text("Sélectionnez une session pour voir son contenu")
                                .font(.caption)
                                .foregroundColor(.secondary)
                        }
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                    }
                }
            }
        }
        .onAppear(perform: loadSessionLogs)
        .alert("Supprimer la session", isPresented: $showingDeleteAlert) {
            Button("Annuler", role: .cancel) {}
            Button("Supprimer", role: .destructive) {
                if let logToDelete = logToDelete {
                    deleteSession(logToDelete)
                }
            }
        } message: {
            if let logToDelete = logToDelete {
                Text("Voulez-vous vraiment supprimer la session '\(logToDelete.displayName)' ?")
            }
        }
    }

    // MARK: - Fonctions de gestion des logs
    private func loadSessionLogs() {
        let fileManager = FileManager.default
        let sessionLogsPath = "~//moulinsart/projects/mono-cli/session_logs"

        print("🔍 DEBUG: Recherche de logs dans: \(sessionLogsPath)")

        do {
            let files = try fileManager.contentsOfDirectory(atPath: sessionLogsPath)
            print("🔍 DEBUG: Fichiers trouvés: \(files.count)")

            let logFiles = files.filter { $0.hasPrefix("session") && $0.hasSuffix(".log") }
            print("🔍 DEBUG: Fichiers de logs trouvés: \(logFiles)")

            sessionLogs = logFiles.compactMap { filename in
                let fullPath = "\(sessionLogsPath)/\(filename)"
                guard let attributes = try? fileManager.attributesOfItem(atPath: fullPath),
                      let modificationDate = attributes[.modificationDate] as? Date else {
                    print("❌ DEBUG: Impossible de lire les attributs de \(filename)")
                    return nil
                }

                print("✅ DEBUG: Log ajouté: \(filename)")
                return SessionLog(
                    filename: filename,
                    path: fullPath,
                    modificationDate: modificationDate
                )
            }
            .sorted { $0.modificationDate > $1.modificationDate }

            print("🔍 DEBUG: Total logs chargés: \(sessionLogs.count)")
            lastRefresh = Date()
        } catch {
            print("❌ DEBUG: Erreur lors du chargement des logs: \(error)")
        }
    }

    private func loadLogContent(for log: SessionLog) {
        print("🔍 DEBUG: Tentative de chargement du log: \(log.filename)")
        print("🔍 DEBUG: Chemin: \(log.path)")

        do {
            let content = try String(contentsOfFile: log.path, encoding: .utf8)
            print("🔍 DEBUG: Contenu chargé, taille: \(content.count) caractères")
            print("🔍 DEBUG: Début du contenu: \(String(content.prefix(100)))")
            logContent = content
        } catch {
            print("❌ DEBUG: Erreur chargement fichier: \(error)")
            logContent = "Erreur lors du chargement du fichier: \(error.localizedDescription)"
        }
    }

    private func formatTime(_ date: Date) -> String {
        let formatter = DateFormatter()
        formatter.timeStyle = .medium
        return formatter.string(from: date)
    }

    private func deleteSession(_ log: SessionLog) {
        do {
            try FileManager.default.removeItem(atPath: log.path)

            // Si la session supprimée était sélectionnée, on vide la sélection
            if selectedLog?.filename == log.filename {
                selectedLog = nil
                logContent = ""
            }

            // Rafraîchir la liste
            loadSessionLogs()

        } catch {
            print("Erreur lors de la suppression du fichier: \(error)")
        }
    }
}

// MARK: - Modèle de données pour les logs
struct SessionLog: Hashable, Identifiable {
    var id: String { filename }
    let filename: String
    let path: String
    let modificationDate: Date

    var displayName: String {
        filename.replacingOccurrences(of: "session_", with: "Session ")
               .replacingOccurrences(of: ".log", with: "")
    }
}