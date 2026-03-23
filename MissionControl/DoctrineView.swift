import SwiftUI

struct DoctrineView: View {
    @StateObject private var doctrineManager = DoctrineManager()
    @State private var nouvelleDoctrineData = NouvelleDoctrine()
    @State private var ordreSelectionne: OrdreDuMaitre?
    @State private var showingAddForm = false
    @State private var modeEdition = false

    var body: some View {
        HSplitView {
            // 📋 Colonne Gauche - Liste des Ordres
            listeOrdresView
                .frame(minWidth: 500)

            // ✏️ Colonne Droite - Formulaire
            formulaireView
                .frame(minWidth: 400)
        }
        .navigationTitle("🎯 Doctrine du Maître Jedi")
        .toolbar {
            ToolbarItemGroup(placement: .automatic) {
                Button(action: doctrineManager.chargerOrdres) {
                    Image(systemName: "arrow.clockwise")
                }
                .help("Actualiser")

                Button(action: nouvelOrdre) {
                    Label("Nouvel Ordre", systemImage: "plus.circle.fill")
                }
                .help("Créer un nouvel ordre")
            }
        }
        .alert("Erreur", isPresented: .constant(doctrineManager.errorMessage != nil)) {
            Button("OK") {
                doctrineManager.errorMessage = nil
            }
        } message: {
            Text(doctrineManager.errorMessage ?? "")
        }
    }

    // MARK: - Liste des Ordres (Colonne Gauche)
    private var listeOrdresView: some View {
        VStack(spacing: 0) {
            // Header
            HStack {
                Label("Ordres du Maître", systemImage: "scroll")
                    .font(.headline)
                    .foregroundColor(.primary)

                Spacer()

                if doctrineManager.isLoading {
                    ProgressView()
                        .scaleEffect(0.8)
                }

                Text("\(doctrineManager.ordres.count) ordres")
                    .font(.caption)
                    .foregroundColor(.secondary)
            }
            .padding()
            .background(Color(.controlBackgroundColor))

            Divider()

            // Liste scrollable par catégories
            ScrollView {
                LazyVStack(spacing: 12) {
                    ForEach(Array(doctrineManager.ordresParCategorie().keys.sorted()), id: \.self) { categorie in
                        CategorieSection(
                            categorie: categorie,
                            ordres: doctrineManager.ordresParCategorie()[categorie] ?? [],
                            ordreSelectionne: $ordreSelectionne,
                            onSupprimer: { ordre in
                                doctrineManager.supprimerOrdre(ordre)
                            },
                            onModifier: { ordre in
                                chargerPourEdition(ordre)
                            }
                        )
                    }

                    if doctrineManager.ordres.isEmpty && !doctrineManager.isLoading {
                        VStack(spacing: 16) {
                            Image(systemName: "scroll")
                                .font(.system(size: 48))
                                .foregroundColor(.secondary)

                            Text("Aucun ordre dans la Doctrine")
                                .font(.headline)
                                .foregroundColor(.secondary)

                            Text("Commencez par créer votre premier ordre du Maître")
                                .font(.caption)
                                .foregroundColor(.secondary)

                            Button(action: nouvelOrdre) {
                                Label("Créer le Premier Ordre", systemImage: "plus.circle.fill")
                            }
                            .buttonStyle(.borderedProminent)
                        }
                        .padding(.top, 40)
                    }
                }
                .padding()
            }
        }
    }

    // MARK: - Formulaire (Colonne Droite)
    private var formulaireView: some View {
        VStack(spacing: 0) {
            // Header du formulaire
            HStack {
                Label(modeEdition ? "Modifier l'Ordre" : "Nouvel Ordre",
                      systemImage: modeEdition ? "pencil.circle" : "plus.circle")
                    .font(.headline)
                    .foregroundColor(.primary)

                Spacer()

                if modeEdition {
                    Button("Annuler") {
                        annulerEdition()
                    }
                }
            }
            .padding()
            .background(Color(.controlBackgroundColor))

            Divider()

            // Contenu du formulaire
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    // Catégorie
                    VStack(alignment: .leading, spacing: 8) {
                        Label("Catégorie", systemImage: "folder")
                            .font(.headline)

                        Picker("Catégorie", selection: $nouvelleDoctrineData.categorie) {
                            ForEach(doctrineManager.categories, id: \.self) { categorie in
                                HStack {
                                    Text(categorieIcon(categorie))
                                    Text(categorie.capitalized)
                                }
                                .tag(categorie)
                            }
                        }
                        .pickerStyle(.menu)
                    }

                    // Instruction principale
                    VStack(alignment: .leading, spacing: 8) {
                        Label("Instruction", systemImage: "exclamationmark.shield")
                            .font(.headline)

                        TextEditor(text: $nouvelleDoctrineData.instruction)
                            .frame(minHeight: 80)
                            .overlay(
                                RoundedRectangle(cornerRadius: 8)
                                    .stroke(Color.secondary.opacity(0.3))
                            )

                        Text("L'ordre permanent que l'agent devra respecter")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }

                    // Description
                    VStack(alignment: .leading, spacing: 8) {
                        Label("Description (optionnel)", systemImage: "text.alignleft")
                            .font(.headline)

                        TextEditor(text: $nouvelleDoctrineData.description)
                            .frame(minHeight: 60)
                            .overlay(
                                RoundedRectangle(cornerRadius: 8)
                                    .stroke(Color.secondary.opacity(0.3))
                            )

                        Text("Explication du contexte et de l'objectif")
                            .font(.caption)
                            .foregroundColor(.secondary)
                    }

                    // Priorité
                    VStack(alignment: .leading, spacing: 8) {
                        Label("Priorité", systemImage: "exclamationmark.triangle")
                            .font(.headline)

                        HStack {
                            Text("1 (Critique)")
                            Slider(
                                value: Binding(
                                    get: { Double(nouvelleDoctrineData.priorite) },
                                    set: { nouvelleDoctrineData.priorite = Int($0) }
                                ),
                                in: 1...4,
                                step: 1
                            )
                            Text("4 (Optionnel)")
                        }

                        Text(prioriteDescription(nouvelleDoctrineData.priorite))
                            .font(.caption)
                            .foregroundColor(prioriteColor(nouvelleDoctrineData.priorite))
                    }

                    // Auteur
                    VStack(alignment: .leading, spacing: 8) {
                        Label("Auteur", systemImage: "person")
                            .font(.headline)

                        TextField("Nom de l'auteur", text: $nouvelleDoctrineData.auteur)
                            .textFieldStyle(.roundedBorder)
                    }

                    Spacer(minLength: 20)

                    // Boutons d'action
                    HStack {
                        if !modeEdition {
                            Button(action: effacerFormulaire) {
                                Label("Effacer", systemImage: "trash")
                            }
                            .foregroundColor(.red)
                        }

                        Spacer()

                        Button(action: modeEdition ? sauvegarderModification : graverOrdre) {
                            Label(modeEdition ? "Mettre à Jour" : "Graver l'Ordre",
                                  systemImage: modeEdition ? "checkmark.circle" : "flame")
                        }
                        .buttonStyle(.borderedProminent)
                        .disabled(nouvelleDoctrineData.instruction.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                    }
                }
                .padding()
            }
        }
    }

    // MARK: - Actions

    private func nouvelOrdre() {
        modeEdition = false
        ordreSelectionne = nil
        nouvelleDoctrineData = NouvelleDoctrine()
        showingAddForm = true
    }

    private func chargerPourEdition(_ ordre: OrdreDuMaitre) {
        modeEdition = true
        ordreSelectionne = ordre
        nouvelleDoctrineData = NouvelleDoctrine(
            categorie: ordre.categorie,
            instruction: ordre.instruction,
            description: ordre.description ?? "",
            priorite: ordre.priorite,
            profilsCibles: ordre.profilsCibles ?? [],
            auteur: ordre.auteur ?? "Maître Jedi",
            exemples: ordre.exemples ?? []
        )
        showingAddForm = true
    }

    private func annulerEdition() {
        modeEdition = false
        ordreSelectionne = nil
        nouvelleDoctrineData = NouvelleDoctrine()
    }

    private func graverOrdre() {
        doctrineManager.ajouterOrdre(nouvelleDoctrineData)
        nouvelleDoctrineData = NouvelleDoctrine()
        showingAddForm = false
    }

    private func sauvegarderModification() {
        // TODO: Implémenter la modification
        annulerEdition()
    }

    private func effacerFormulaire() {
        nouvelleDoctrineData = NouvelleDoctrine()
    }

    // MARK: - Helpers

    private func categorieIcon(_ categorie: String) -> String {
        switch categorie.lowercased() {
        case "developpement": return "💻"
        case "securite": return "🔒"
        case "preferences": return "⚙️"
        case "contraintes_techniques": return "🔧"
        default: return "📋"
        }
    }

    private func prioriteDescription(_ priorite: Int) -> String {
        switch priorite {
        case 1: return "🔴 CRITIQUE - Ne JAMAIS ignorer"
        case 2: return "🟡 IMPORTANT - Priorité élevée"
        case 3: return "🟢 NORMAL - Application standard"
        case 4: return "🔵 OPTIONNEL - Si possible"
        default: return ""
        }
    }

    private func prioriteColor(_ priorite: Int) -> Color {
        switch priorite {
        case 1: return .red
        case 2: return .orange
        case 3: return .green
        case 4: return .blue
        default: return .secondary
        }
    }
}

// MARK: - Section par Catégorie
struct CategorieSection: View {
    let categorie: String
    let ordres: [OrdreDuMaitre]
    @Binding var ordreSelectionne: OrdreDuMaitre?
    let onSupprimer: (OrdreDuMaitre) -> Void
    let onModifier: (OrdreDuMaitre) -> Void

    @State private var isExpanded = true

    var body: some View {
        VStack(spacing: 0) {
            // Header de catégorie
            HStack {
                Button(action: { isExpanded.toggle() }) {
                    HStack {
                        Text(categorieIcon)
                        Text(categorie.capitalized)
                            .font(.headline)
                        Spacer()
                        Text("\(ordres.count)")
                            .font(.caption)
                            .padding(.horizontal, 8)
                            .padding(.vertical, 2)
                            .background(Color.secondary.opacity(0.2))
                            .cornerRadius(12)

                        Image(systemName: isExpanded ? "chevron.down" : "chevron.right")
                    }
                }
                .buttonStyle(.plain)
            }
            .padding()
            .background(Color(.controlBackgroundColor))
            .cornerRadius(8)

            if isExpanded {
                VStack(spacing: 4) {
                    ForEach(ordres) { ordre in
                        OrdreRow(
                            ordre: ordre,
                            isSelected: ordreSelectionne?.id == ordre.id,
                            onSelect: { ordreSelectionne = ordre },
                            onSupprimer: { onSupprimer(ordre) },
                            onModifier: { onModifier(ordre) }
                        )
                    }
                }
                .padding(.top, 8)
            }
        }
    }

    private var categorieIcon: String {
        switch categorie.lowercased() {
        case "developpement": return "💻"
        case "securite": return "🔒"
        case "preferences": return "⚙️"
        case "contraintes_techniques": return "🔧"
        default: return "📋"
        }
    }
}

// MARK: - Ligne d'Ordre
struct OrdreRow: View {
    let ordre: OrdreDuMaitre
    let isSelected: Bool
    let onSelect: () -> Void
    let onSupprimer: () -> Void
    let onModifier: () -> Void

    var body: some View {
        HStack(alignment: .top, spacing: 12) {
            Text(ordre.prioriteIcon)
                .font(.title2)

            VStack(alignment: .leading, spacing: 4) {
                Text(ordre.instruction)
                    .font(.body)
                    .fontWeight(.medium)
                    .lineLimit(3)

                if let description = ordre.description, !description.isEmpty {
                    Text(description)
                        .font(.caption)
                        .foregroundColor(.secondary)
                        .lineLimit(2)
                }

                HStack {
                    Text(ordre.prioriteLabel)
                        .font(.caption2)
                        .padding(.horizontal, 6)
                        .padding(.vertical, 2)
                        .background(Color.secondary.opacity(0.15))
                        .cornerRadius(4)

                    if let auteur = ordre.auteur {
                        Text("par \(auteur)")
                            .font(.caption2)
                            .foregroundColor(.secondary)
                    }

                    Spacer()

                    Text(ordre.createdAt, style: .relative)
                        .font(.caption2)
                        .foregroundColor(.secondary)
                }
            }

            Spacer()

            VStack(spacing: 4) {
                Button(action: onModifier) {
                    Image(systemName: "pencil")
                        .foregroundColor(.blue)
                }
                .buttonStyle(.plain)
                .help("Modifier")

                Button(action: onSupprimer) {
                    Image(systemName: "trash")
                        .foregroundColor(.red)
                }
                .buttonStyle(.plain)
                .help("Supprimer")
            }
        }
        .padding()
        .background(isSelected ? Color.blue.opacity(0.1) : Color(.controlBackgroundColor))
        .cornerRadius(8)
        .overlay(
            RoundedRectangle(cornerRadius: 8)
                .stroke(isSelected ? Color.blue : Color.clear, lineWidth: 2)
        )
        .onTapGesture {
            onSelect()
        }
    }
}