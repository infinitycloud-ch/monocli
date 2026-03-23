import Foundation
import Combine
import SwiftUI

// 🎯 MODÈLES DE DONNÉES POUR LA DOCTRINE

struct OrdreDuMaitre: Identifiable, Codable, Equatable {
    var id: Int
    let createdAt: Date
    var updatedAt: Date
    var categorie: String
    var instruction: String
    var description: String?
    var priorite: Int
    var actif: Bool
    var profilsCibles: [String]?
    var auteur: String?
    var version: String
    var exemples: [String]?

    init(id: Int, createdAt: Date, updatedAt: Date, categorie: String,
         instruction: String, description: String?, priorite: Int, actif: Bool,
         profilsCibles: [String]?, auteur: String?, version: String, exemples: [String]?) {
        self.id = id
        self.createdAt = createdAt
        self.updatedAt = updatedAt
        self.categorie = categorie
        self.instruction = instruction
        self.description = description
        self.priorite = priorite
        self.actif = actif
        self.profilsCibles = profilsCibles
        self.auteur = auteur
        self.version = version
        self.exemples = exemples
    }

    enum CodingKeys: String, CodingKey {
        case id, createdAt, updatedAt, categorie, instruction, description, priorite, actif, auteur, version
        case profilsCibles = "profils_cibles"
        case exemples
    }

    var prioriteIcon: String {
        switch priorite {
        case 1: return "🔴"
        case 2: return "🟡"
        case 3: return "🟢"
        case 4: return "🔵"
        default: return "⚪"
        }
    }

    var prioriteLabel: String {
        switch priorite {
        case 1: return "Critique"
        case 2: return "Important"
        case 3: return "Normal"
        case 4: return "Optionnel"
        default: return "Indéfini"
        }
    }

    var categorieIcon: String {
        switch categorie.lowercased() {
        case "developpement": return "💻"
        case "securite": return "🔒"
        case "preferences": return "⚙️"
        case "contraintes_techniques": return "🔧"
        default: return "📋"
        }
    }
}

struct NouvelleDoctrine {
    var categorie: String = "preferences"
    var instruction: String = ""
    var description: String = ""
    var priorite: Int = 3
    var profilsCibles: [String] = []
    var auteur: String = "Maître Jedi"
    var exemples: [String] = []
}

// MARK: - Gestionnaire de Doctrine
class DoctrineManager: ObservableObject {
    @Published var ordres: [OrdreDuMaitre] = []
    @Published var categories: [String] = [
        "developpement",
        "securite",
        "preferences",
        "contraintes_techniques"
    ]
    @Published var isLoading = false
    @Published var errorMessage: String?

    private let databaseManager = DatabaseManager()

    init() {
        chargerOrdres()
    }

    func chargerOrdres() {
        isLoading = true
        errorMessage = nil

        DispatchQueue.global(qos: .userInitiated).async {
            let ordresCharges = self.databaseManager.fetchAllOrders()

            DispatchQueue.main.async {
                self.isLoading = false
                self.ordres = ordresCharges.sorted { $0.priorite < $1.priorite }

                if let dbError = self.databaseManager.errorMessage {
                    self.errorMessage = dbError
                }
            }
        }
    }

    func ajouterOrdre(_ nouvelOrdre: NouvelleDoctrine) {
        guard !nouvelOrdre.instruction.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            errorMessage = "L'instruction ne peut pas être vide"
            return
        }

        isLoading = true
        errorMessage = nil

        DispatchQueue.global(qos: .userInitiated).async {
            let success = self.databaseManager.addOrder(nouvelOrdre)

            DispatchQueue.main.async {
                self.isLoading = false

                if success {
                    // Recharger les ordres après ajout
                    self.chargerOrdres()
                } else {
                    if let dbError = self.databaseManager.errorMessage {
                        self.errorMessage = dbError
                    }
                }
            }
        }
    }

    func supprimerOrdre(_ ordre: OrdreDuMaitre) {
        isLoading = true
        errorMessage = nil

        DispatchQueue.global(qos: .userInitiated).async {
            let success = self.databaseManager.deleteOrder(ordre)

            DispatchQueue.main.async {
                self.isLoading = false

                if success {
                    // Recharger les ordres après suppression
                    self.chargerOrdres()
                } else {
                    if let dbError = self.databaseManager.errorMessage {
                        self.errorMessage = dbError
                    }
                }
            }
        }
    }

    func modifierOrdre(_ ordre: OrdreDuMaitre, nouvelleInstruction: String) {
        guard !nouvelleInstruction.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            errorMessage = "L'instruction ne peut pas être vide"
            return
        }

        isLoading = true
        errorMessage = nil

        DispatchQueue.global(qos: .userInitiated).async {
            var ordreModifie = ordre
            ordreModifie.instruction = nouvelleInstruction
            let success = self.databaseManager.updateOrder(ordreModifie)

            DispatchQueue.main.async {
                self.isLoading = false

                if success {
                    // Recharger les ordres après modification
                    self.chargerOrdres()
                } else {
                    if let dbError = self.databaseManager.errorMessage {
                        self.errorMessage = dbError
                    }
                }
            }
        }
    }

    func ordresParCategorie() -> [String: [OrdreDuMaitre]] {
        Dictionary(grouping: ordres) { $0.categorie }
    }
}