import Foundation
import SQLite3
import Combine

// 🧠 Modèles de données pour la Mémoire Sémantique
struct Strategy: Identifiable, Codable {
    let id: Int
    let name: String
    let objective: String
    let status: String
    let sessionLog: String
    let createdAt: Date
    let updatedAt: Date
}

struct Step: Identifiable, Codable {
    let id: Int
    let strategyId: Int
    let name: String
    let command: String
    let expectedOutput: String
    let actualOutput: String?
    let status: String
    let executionTime: Double?
}

struct Entity: Identifiable, Codable {
    let id: Int
    let name: String
    let type: String // "file", "directory", "service", "concept"
    let description: String
    let context: String
    let frequency: Int
}

struct BestPractice: Identifiable, Codable {
    let id: Int
    let category: String
    let title: String
    let description: String
    let example: String
    let successRate: Double
    let lastUsed: Date
}

class MemoryManager: ObservableObject {
    @Published var strategies: [Strategy] = []
    @Published var recentSteps: [Step] = []
    @Published var topEntities: [Entity] = []
    @Published var bestPractices: [BestPractice] = []
    @Published var isLoading = false
    @Published var currentProfile: Profile?

    private var db: OpaquePointer?
    private var currentDbPath: String?

    deinit {
        closeDatabase()
    }

    func loadMemory(for profile: Profile?) {
        // Utiliser directement la base de données principale MonoCLI
        let dbPath = "~//moulinsart/projects/mono-cli/monocli.db"

        if currentDbPath != dbPath {
            closeDatabase()
            openDatabase(path: dbPath)
        }

        refreshData()
    }

    private func openDatabase(path: String) {
        currentDbPath = path

        // Créer le dossier parent si nécessaire
        let parentDir = (path as NSString).deletingLastPathComponent
        try? FileManager.default.createDirectory(atPath: parentDir, withIntermediateDirectories: true)

        if sqlite3_open(path, &db) != SQLITE_OK {
            print("Erreur ouverture base: \(String(cString: sqlite3_errmsg(db)))")
            return
        }

        createTablesIfNeeded()
    }

    private func closeDatabase() {
        if db != nil {
            sqlite3_close(db)
            db = nil
        }
        currentDbPath = nil
    }

    private func clearData() {
        DispatchQueue.main.async {
            self.strategies = []
            self.recentSteps = []
            self.topEntities = []
            self.bestPractices = []
        }
    }

    private func createTablesIfNeeded() {
        let createStrategiesTable = """
        CREATE TABLE IF NOT EXISTS strategies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            objective TEXT NOT NULL,
            status TEXT NOT NULL,
            session_log TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """

        let createStepsTable = """
        CREATE TABLE IF NOT EXISTS steps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            strategy_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            command TEXT NOT NULL,
            expected_output TEXT NOT NULL,
            actual_output TEXT,
            status TEXT NOT NULL,
            execution_time REAL,
            FOREIGN KEY (strategy_id) REFERENCES strategies (id) ON DELETE CASCADE
        );
        """

        let createEntitiesTable = """
        CREATE TABLE IF NOT EXISTS entities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            type TEXT NOT NULL,
            description TEXT NOT NULL,
            context TEXT NOT NULL,
            frequency INTEGER DEFAULT 1
        );
        """

        let createBestPracticesTable = """
        CREATE TABLE IF NOT EXISTS best_practices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            example TEXT NOT NULL,
            success_rate REAL NOT NULL,
            last_used TEXT NOT NULL
        );
        """

        for sql in [createStrategiesTable, createStepsTable, createEntitiesTable, createBestPracticesTable] {
            if sqlite3_exec(db, sql, nil, nil, nil) != SQLITE_OK {
                print("Erreur création table: \(String(cString: sqlite3_errmsg(db)))")
            }
        }
    }

    func refreshData() {
        guard db != nil else { return }

        DispatchQueue.main.async {
            self.isLoading = true
        }

        DispatchQueue.global(qos: .userInitiated).async {
            let strategies = self.loadStrategies()
            let steps = self.loadRecentSteps()
            let entities = self.loadTopEntities()
            let practices = self.loadBestPractices()

            DispatchQueue.main.async {
                self.strategies = strategies
                self.recentSteps = steps
                self.topEntities = entities
                self.bestPractices = practices
                self.isLoading = false
            }
        }
    }

    private func loadStrategies() -> [Strategy] {
        guard db != nil else { return [] }

        var strategies: [Strategy] = []
        let sql = "SELECT id, name, objective, status, session_log, created_at, updated_at FROM strategies ORDER BY updated_at DESC LIMIT 50"

        var statement: OpaquePointer?
        if sqlite3_prepare_v2(db, sql, -1, &statement, nil) == SQLITE_OK {
            while sqlite3_step(statement) == SQLITE_ROW {
                let id = Int(sqlite3_column_int(statement, 0))

                // Safe string extraction with nil checking
                let name = sqlite3_column_text(statement, 1) != nil ? String(cString: sqlite3_column_text(statement, 1)) : "Inconnu"
                let objective = sqlite3_column_text(statement, 2) != nil ? String(cString: sqlite3_column_text(statement, 2)) : ""
                let status = sqlite3_column_text(statement, 3) != nil ? String(cString: sqlite3_column_text(statement, 3)) : "PENDING"
                let sessionLog = sqlite3_column_text(statement, 4) != nil ? String(cString: sqlite3_column_text(statement, 4)) : ""

                let createdAtText = sqlite3_column_text(statement, 5) != nil ? String(cString: sqlite3_column_text(statement, 5)) : ""
                let updatedAtText = sqlite3_column_text(statement, 6) != nil ? String(cString: sqlite3_column_text(statement, 6)) : ""

                let createdAt = ISO8601DateFormatter().date(from: createdAtText) ?? Date()
                let updatedAt = ISO8601DateFormatter().date(from: updatedAtText) ?? Date()

                strategies.append(Strategy(
                    id: id,
                    name: name,
                    objective: objective,
                    status: status,
                    sessionLog: sessionLog,
                    createdAt: createdAt,
                    updatedAt: updatedAt
                ))
            }
        }
        sqlite3_finalize(statement)

        return strategies
    }

    private func loadRecentSteps() -> [Step] {
        guard db != nil else { return [] }

        var steps: [Step] = []
        let sql = """
        SELECT s.id, s.strategy_id, s.name, s.command, s.expected_output, s.actual_output, s.status, s.execution_time
        FROM steps s
        INNER JOIN strategies st ON s.strategy_id = st.id
        ORDER BY st.updated_at DESC
        LIMIT 100
        """

        var statement: OpaquePointer?
        if sqlite3_prepare_v2(db, sql, -1, &statement, nil) == SQLITE_OK {
            while sqlite3_step(statement) == SQLITE_ROW {
                let id = Int(sqlite3_column_int(statement, 0))
                let strategyId = Int(sqlite3_column_int(statement, 1))
                let name = sqlite3_column_text(statement, 2) != nil ? String(cString: sqlite3_column_text(statement, 2)) : "Inconnu"
                let command = sqlite3_column_text(statement, 3) != nil ? String(cString: sqlite3_column_text(statement, 3)) : ""
                let expectedOutput = sqlite3_column_text(statement, 4) != nil ? String(cString: sqlite3_column_text(statement, 4)) : ""

                let actualOutput: String? = sqlite3_column_text(statement, 5) != nil ?
                    String(cString: sqlite3_column_text(statement, 5)) : nil

                let status = sqlite3_column_text(statement, 6) != nil ? String(cString: sqlite3_column_text(statement, 6)) : "PENDING"

                let executionTime: Double? = sqlite3_column_type(statement, 7) != SQLITE_NULL ?
                    sqlite3_column_double(statement, 7) : nil

                steps.append(Step(
                    id: id,
                    strategyId: strategyId,
                    name: name,
                    command: command,
                    expectedOutput: expectedOutput,
                    actualOutput: actualOutput,
                    status: status,
                    executionTime: executionTime
                ))
            }
        }
        sqlite3_finalize(statement)

        return steps
    }

    private func loadTopEntities() -> [Entity] {
        guard db != nil else { return [] }

        var entities: [Entity] = []
        let sql = "SELECT id, name, type, description, context, frequency FROM entities ORDER BY frequency DESC LIMIT 50"

        var statement: OpaquePointer?
        if sqlite3_prepare_v2(db, sql, -1, &statement, nil) == SQLITE_OK {
            while sqlite3_step(statement) == SQLITE_ROW {
                let id = Int(sqlite3_column_int(statement, 0))
                let name = sqlite3_column_text(statement, 1) != nil ? String(cString: sqlite3_column_text(statement, 1)) : "Inconnu"
                let type = sqlite3_column_text(statement, 2) != nil ? String(cString: sqlite3_column_text(statement, 2)) : ""
                let description = sqlite3_column_text(statement, 3) != nil ? String(cString: sqlite3_column_text(statement, 3)) : ""
                let context = sqlite3_column_text(statement, 4) != nil ? String(cString: sqlite3_column_text(statement, 4)) : ""
                let frequency = Int(sqlite3_column_int(statement, 5))

                entities.append(Entity(
                    id: id,
                    name: name,
                    type: type,
                    description: description,
                    context: context,
                    frequency: frequency
                ))
            }
        }
        sqlite3_finalize(statement)

        return entities
    }

    private func loadBestPractices() -> [BestPractice] {
        guard db != nil else { return [] }

        var practices: [BestPractice] = []
        let sql = "SELECT id, category, title, description, example, success_rate, last_used FROM best_practices ORDER BY success_rate DESC LIMIT 50"

        var statement: OpaquePointer?
        if sqlite3_prepare_v2(db, sql, -1, &statement, nil) == SQLITE_OK {
            while sqlite3_step(statement) == SQLITE_ROW {
                let id = Int(sqlite3_column_int(statement, 0))
                let category = sqlite3_column_text(statement, 1) != nil ? String(cString: sqlite3_column_text(statement, 1)) : "Général"
                let title = sqlite3_column_text(statement, 2) != nil ? String(cString: sqlite3_column_text(statement, 2)) : "Inconnu"
                let description = sqlite3_column_text(statement, 3) != nil ? String(cString: sqlite3_column_text(statement, 3)) : ""
                let example = sqlite3_column_text(statement, 4) != nil ? String(cString: sqlite3_column_text(statement, 4)) : ""
                let successRate = sqlite3_column_double(statement, 5)
                let lastUsedText = sqlite3_column_text(statement, 6) != nil ? String(cString: sqlite3_column_text(statement, 6)) : ""
                let lastUsed = ISO8601DateFormatter().date(from: lastUsedText) ?? Date()

                practices.append(BestPractice(
                    id: id,
                    category: category,
                    title: title,
                    description: description,
                    example: example,
                    successRate: successRate,
                    lastUsed: lastUsed
                ))
            }
        }
        sqlite3_finalize(statement)

        return practices
    }
}