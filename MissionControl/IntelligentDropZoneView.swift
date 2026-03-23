//
//  IntelligentDropZoneView.swift
//  MonoCLI-MissionControl
//
//  Zone de drop intelligente avec génération de playbooks via IA
//

import SwiftUI
import UniformTypeIdentifiers

struct IntelligentDropZoneView: View {
    @StateObject private var generator = PlaybookGeneratorService()

    let playbooksPath: String
    let onPlaybookGenerated: () -> Void

    @State private var isDragOver = false
    @State private var showGenerationView = false
    @State private var droppedContent = ""
    @State private var droppedFileName = ""
    @State private var showAlert = false
    @State private var alertMessage = ""

    var body: some View {
        VStack(spacing: 16) {
            // Zone de drop principale
            RoundedRectangle(cornerRadius: 12)
                .foregroundColor(isDragOver ? Color.blue.opacity(0.2) : Color.gray.opacity(0.1))
                .overlay(
                    RoundedRectangle(cornerRadius: 12)
                        .stroke(isDragOver ? Color.blue : Color.gray.opacity(0.3), lineWidth: isDragOver ? 3 : 2)
                )
                .frame(height: 120)
                .overlay(
                    VStack(spacing: 8) {
                        Image(systemName: isDragOver ? "doc.badge.plus" : "doc.on.doc")
                            .font(.system(size: 30))
                            .foregroundColor(isDragOver ? .blue : .gray)

                        Text(isDragOver ? "Relâcher pour générer un playbook" : "Glissez ici tout type de fichier")
                            .font(.headline)
                            .foregroundColor(isDragOver ? .blue : .secondary)

                        Text("Texte, YAML, instructions → Playbook intelligent")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }
                )
                .onDrop(of: [.fileURL, .text], isTargeted: $isDragOver) { providers in
                    handleDrop(providers: providers)
                    return true
                }

            // Feedback de génération
            if generator.isGenerating {
                VStack(spacing: 8) {
                    HStack {
                        ProgressView()
                            .scaleEffect(0.8)

                        Text(generator.generationProgress)
                            .font(.subheadline)
                            .foregroundColor(.secondary)
                    }

                    if !generator.detailedProgress.isEmpty {
                        ScrollView {
                            VStack(alignment: .leading, spacing: 4) {
                                ForEach(generator.detailedProgress, id: \.self) { step in
                                    HStack {
                                        Text(step)
                                            .font(.caption)
                                            .foregroundColor(.secondary)
                                        Spacer()
                                    }
                                }
                            }
                        }
                        .frame(maxHeight: 100)
                        .padding(.horizontal, 8)
                    }
                }
                .padding()
                .background(Color.blue.opacity(0.05))
                .cornerRadius(8)
            }
        }
        .alert("Génération de playbook", isPresented: $showAlert) {
            Button("OK") { }
        } message: {
            Text(alertMessage)
        }
    }

    private func handleDrop(providers: [NSItemProvider]) {
        guard let provider = providers.first else { return }

        // Gestion des fichiers
        if provider.hasItemConformingToTypeIdentifier(UTType.fileURL.identifier) {
            provider.loadItem(forTypeIdentifier: UTType.fileURL.identifier, options: nil) { (data, error) in
                if let error = error {
                    DispatchQueue.main.async {
                        alertMessage = "Erreur lecture fichier: \(error.localizedDescription)"
                        showAlert = true
                    }
                    return
                }

                guard let urlData = data as? Data,
                      let url = URL(dataRepresentation: urlData, relativeTo: nil) else {
                    DispatchQueue.main.async {
                        alertMessage = "Impossible de lire l'URL du fichier"
                        showAlert = true
                    }
                    return
                }

                readFileAndGenerate(from: url)
            }
        }
        // Gestion du texte direct
        else if provider.hasItemConformingToTypeIdentifier(UTType.text.identifier) {
            provider.loadItem(forTypeIdentifier: UTType.text.identifier, options: nil) { (data, error) in
                if let error = error {
                    DispatchQueue.main.async {
                        alertMessage = "Erreur lecture texte: \(error.localizedDescription)"
                        showAlert = true
                    }
                    return
                }

                if let text = data as? String {
                    DispatchQueue.main.async {
                        droppedContent = text
                        droppedFileName = "texte_direct.txt"
                        generatePlaybook()
                    }
                }
            }
        }
    }

    private func readFileAndGenerate(from url: URL) {
        guard url.startAccessingSecurityScopedResource() else {
            DispatchQueue.main.async {
                alertMessage = "Impossible d'accéder au fichier (permissions)"
                showAlert = true
            }
            return
        }

        defer { url.stopAccessingSecurityScopedResource() }

        do {
            let content = try String(contentsOf: url, encoding: .utf8)

            DispatchQueue.main.async {
                droppedContent = content
                droppedFileName = url.lastPathComponent
                generatePlaybook()
            }
        } catch {
            DispatchQueue.main.async {
                alertMessage = "Erreur lecture contenu: \(error.localizedDescription)"
                showAlert = true
            }
        }
    }

    private func generatePlaybook() {
        Task {
            do {
                let generatedFileName = try await generator.generatePlaybookFromContent(
                    droppedContent,
                    fileName: droppedFileName,
                    playbooksPath: playbooksPath
                )

                await MainActor.run {
                    alertMessage = "Playbook généré avec succès: \(generatedFileName)"
                    showAlert = true
                    onPlaybookGenerated()
                }
            } catch {
                await MainActor.run {
                    alertMessage = "Erreur génération: \(error.localizedDescription)"
                    showAlert = true
                }
            }
        }
    }
}

#Preview {
    IntelligentDropZoneView(
        playbooksPath: "/tmp/playbooks",
        onPlaybookGenerated: {}
    )
    .padding()
}