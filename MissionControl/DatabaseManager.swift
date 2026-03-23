import Foundation
import GRDB
import Combine

// 🗄️ GESTIONNAIRE D'ACCÈS DIRECT À SQLITE
class DatabaseManager: ObservableObject {
    private var dbQueue: DatabaseQueue?
    private let dbPath: String

    @Published var isConnected = false
    @Published var errorMessage: String?

    init() {
        // Chemin vers la base de données MonoCLI
        self.dbPath = "~//moulinsart/projects/mono-cli/monocli.db"
        connectToDatabase()
    }

    private func connectToDatabase() {
        do {
            // Créer le dossier parent si nécessaire
            let parentDir = (dbPath as NSString).deletingLastPathComponent
            try FileManager.default.createDirectory(atPath: parentDir, withIntermediateDirectories: true)

            // Ouvrir la base de données
            dbQueue = try DatabaseQueue(path: dbPath)

            // Créer les tables si elles n'existent pas
            try dbQueue?.write { db in
                try createTablesIfNeeded(db)
            }

            isConnected = true
            print("✅ Connexion SQLite établie: \(dbPath)")

        } catch {
            errorMessage = "Erreur connexion SQLite: \(error.localizedDescription)"
            print("❌ Erreur connexion SQLite: \(error)")
        }
    }

    private func createTablesIfNeeded(_ db: Database) throws {
        // Table des ordres du Maître (utilise le schéma existant)
        try db.execute(sql: """
            CREATE TABLE IF NOT EXISTS ordres_du_maitre (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                createdAt DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updatedAt DATETIME NOT NULL,
                categorie TEXT NOT NULL,
                instruction TEXT UNIQUE NOT NULL,
                description TEXT,
                priorite INTEGER NOT NULL DEFAULT 3,
                actif BOOLEAN NOT NULL DEFAULT 1,
                profils_cibles TEXT,
                conditions TEXT,
                auteur TEXT,
                version TEXT NOT NULL DEFAULT '1.0',
                exemples TEXT
            )
        """)

        // Index pour performance
        try db.execute(sql: "CREATE INDEX IF NOT EXISTS idx_categorie_priorite ON ordres_du_maitre (categorie, priorite)")
        try db.execute(sql: "CREATE INDEX IF NOT EXISTS idx_actif ON ordres_du_maitre (actif)")

        print("📊 Tables SQLite créées/vérifiées")
    }

    // MARK: - CRUD Operations pour OrdreDuMaitre

    func fetchAllOrders() -> [OrdreDuMaitre] {
        guard let dbQueue = dbQueue else {
            print("❌ Base de données non connectée")
            return []
        }

        do {
            let orders: [OrdreDuMaitre] = try dbQueue.read { db in
                try OrdreDuMaitre
                    .order(
                        Column("priorite").asc,
                        Column("createdAt").desc
                    )
                    .fetchAll(db)
            }

            print("📖 Lecture de \(orders.count) ordres depuis SQLite")
            return orders

        } catch {
            DispatchQueue.main.async {
                self.errorMessage = "Erreur lecture ordres: \(error.localizedDescription)"
            }
            print("❌ Erreur lecture ordres: \(error)")
            return []
        }
    }

    func addOrder(_ order: NouvelleDoctrine) -> Bool {
        guard let dbQueue = dbQueue else {
            errorMessage = "Base de données non connectée"
            return false
        }

        do {
            try dbQueue.write { db in
                // Encoder les tableaux JSON si nécessaires
                let profilsJson = order.profilsCibles.isEmpty ? nil :
                    String(data: try JSONEncoder().encode(order.profilsCibles), encoding: .utf8)
                let exemplesJson = order.exemples.isEmpty ? nil :
                    String(data: try JSONEncoder().encode(order.exemples), encoding: .utf8)

                // Insérer directement dans la base avec SQL
                let formatter = ISO8601DateFormatter()
                let now = formatter.string(from: Date())

                try db.execute(
                    sql: """
                        INSERT INTO ordres_du_maitre
                        (createdAt, updatedAt, categorie, instruction, description, priorite, actif, profils_cibles, auteur, version, exemples)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    arguments: [
                        now,
                        now,
                        order.categorie,
                        order.instruction,
                        order.description.isEmpty ? nil : order.description,
                        order.priorite,
                        true,
                        profilsJson,
                        order.auteur.isEmpty ? nil : order.auteur,
                        "1.0",
                        exemplesJson
                    ]
                )
            }

            print("✅ Ordre ajouté à SQLite: \(order.instruction)")
            return true

        } catch {
            DispatchQueue.main.async {
                self.errorMessage = "Erreur ajout ordre: \(error.localizedDescription)"
            }
            print("❌ Erreur ajout ordre: \(error)")
            return false
        }
    }

    func deleteOrder(_ order: OrdreDuMaitre) -> Bool {
        guard let dbQueue = dbQueue else {
            errorMessage = "Base de données non connectée"
            return false
        }

        guard order.id > 0 else {
            errorMessage = "Ordre sans ID valide"
            return false
        }
        let orderId = order.id

        do {
            try dbQueue.write { db in
                try db.execute(sql: "DELETE FROM ordres_du_maitre WHERE id = ?", arguments: [orderId])
            }

            print("🗑️ Ordre supprimé de SQLite: ID \(orderId)")
            return true

        } catch {
            DispatchQueue.main.async {
                self.errorMessage = "Erreur suppression ordre: \(error.localizedDescription)"
            }
            print("❌ Erreur suppression ordre: \(error)")
            return false
        }
    }

    func updateOrder(_ order: OrdreDuMaitre) -> Bool {
        guard let dbQueue = dbQueue else {
            errorMessage = "Base de données non connectée"
            return false
        }

        guard order.id > 0 else {
            errorMessage = "Ordre sans ID valide"
            return false
        }
        let orderId = order.id

        do {
            try dbQueue.write { db in
                var updatedOrder = order
                updatedOrder.updatedAt = Date()
                try updatedOrder.update(db)
            }

            print("✏️ Ordre modifié dans SQLite: ID \(orderId)")
            return true

        } catch {
            DispatchQueue.main.async {
                self.errorMessage = "Erreur modification ordre: \(error.localizedDescription)"
            }
            print("❌ Erreur modification ordre: \(error)")
            return false
        }
    }

    // MARK: - Utilitaires

    func getDoctrinePourProfil(_ profil: String) -> [OrdreDuMaitre] {
        let tousLesOrdres = fetchAllOrders()

        return tousLesOrdres.filter { ordre in
            guard let profils = ordre.profilsCibles else { return true } // Applicable à tous
            return profils.contains("*") || profils.contains(profil)
        }
    }

    func genererPromptDoctrine(pour profil: String) -> String {
        let ordres = getDoctrinePourProfil(profil)

        guard !ordres.isEmpty else {
            return ""
        }

        var prompt = "🎯 DOCTRINE DU MAÎTRE JEDI - Ordres Permanents:\n\n"

        // Grouper par catégorie
        let categories = Dictionary(grouping: ordres) { $0.categorie }

        for (categorie, ordresCategorie) in categories.sorted(by: { $0.key < $1.key }) {
            prompt += "📋 \(categorie.uppercased()):\n"

            for ordre in ordresCategorie {
                let prioriteIcon = ordre.prioriteIcon
                prompt += "  \(prioriteIcon) \(ordre.instruction)\n"

                if let description = ordre.description {
                    prompt += "     → \(description)\n"
                }
            }
            prompt += "\n"
        }

        prompt += "⚡ Respectez TOUJOURS ces ordres dans vos actions."

        return prompt
    }
}

// MARK: - Extension GRDB pour OrdreDuMaitre
extension OrdreDuMaitre: FetchableRecord, MutablePersistableRecord {
    static var databaseTableName: String { "ordres_du_maitre" }

    enum Columns: String, ColumnExpression {
        case id, createdAt, updatedAt, categorie, instruction, description
        case priorite, actif, profils_cibles, conditions, auteur, version, exemples
    }

    init(row: Row) {
        id = row[Columns.id] ?? 0

        // Conversion des dates depuis SQLite (gérer DATETIME et REAL)
        if let timestamp: Double = row[Columns.createdAt] {
            // Format timestamp numérique
            createdAt = Date(timeIntervalSince1970: timestamp)
        } else if let dateString: String = row[Columns.createdAt] {
            // Format DATETIME ISO8601
            let formatter = ISO8601DateFormatter()
            createdAt = formatter.date(from: dateString) ?? Date()
        } else {
            createdAt = Date()
        }

        if let timestamp: Double = row[Columns.updatedAt] {
            // Format timestamp numérique
            updatedAt = Date(timeIntervalSince1970: timestamp)
        } else if let dateString: String = row[Columns.updatedAt] {
            // Format DATETIME ISO8601
            let formatter = ISO8601DateFormatter()
            updatedAt = formatter.date(from: dateString) ?? Date()
        } else {
            updatedAt = Date()
        }

        categorie = row[Columns.categorie] ?? ""
        instruction = row[Columns.instruction] ?? ""
        description = row[Columns.description]
        priorite = row[Columns.priorite] ?? 3
        actif = row[Columns.actif] ?? true

        // Parser les JSON
        if let profilsJson: String = row[Columns.profils_cibles] {
            profilsCibles = try? JSONDecoder().decode([String].self, from: profilsJson.data(using: .utf8)!)
        } else {
            profilsCibles = nil
        }

        auteur = row[Columns.auteur]
        version = row[Columns.version] ?? "1.0"

        if let exemplesJson: String = row[Columns.exemples] {
            exemples = try? JSONDecoder().decode([String].self, from: exemplesJson.data(using: .utf8)!)
        } else {
            exemples = nil
        }
    }

    func encode(to container: inout PersistenceContainer) {
        container[Columns.id] = id
        // Encoder les dates en format ISO8601 pour compatibilité DATETIME
        let formatter = ISO8601DateFormatter()
        container[Columns.createdAt] = formatter.string(from: createdAt)
        container[Columns.updatedAt] = formatter.string(from: updatedAt)

        container[Columns.categorie] = categorie
        container[Columns.instruction] = instruction
        container[Columns.description] = description
        container[Columns.priorite] = priorite
        container[Columns.actif] = actif

        // Encoder les JSON
        if let profils = profilsCibles, let data = try? JSONEncoder().encode(profils) {
            container[Columns.profils_cibles] = String(data: data, encoding: .utf8)
        }

        container[Columns.auteur] = auteur
        container[Columns.version] = version

        if let exemples = exemples, let data = try? JSONEncoder().encode(exemples) {
            container[Columns.exemples] = String(data: data, encoding: .utf8)
        }
    }

    mutating func didInsert(_ inserted: InsertionSuccess) {
        id = Int(inserted.rowID)
    }
}

// Fonctions d'aide pour la création d'ordres
extension OrdreDuMaitre {
    static func fromNouvelleDoctrine(_ order: NouvelleDoctrine) -> OrdreDuMaitre {
        return OrdreDuMaitre(
            id: 0, // Sera assigné par didInsert
            createdAt: Date(),
            updatedAt: Date(),
            categorie: order.categorie,
            instruction: order.instruction,
            description: order.description.isEmpty ? nil : order.description,
            priorite: order.priorite,
            actif: true,
            profilsCibles: order.profilsCibles.isEmpty ? nil : order.profilsCibles,
            auteur: order.auteur.isEmpty ? nil : order.auteur,
            version: "1.0",
            exemples: order.exemples.isEmpty ? nil : order.exemples
        )
    }
}