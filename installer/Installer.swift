import AppKit

struct Instrument: Decodable {
    let name: String
    let version: String
    let bundleSuffix: String?
    let versionedSince: String?
    var files: [String] {
        let suffix = (bundleSuffix ?? "") + ".vst3"
        let native = [name + suffix, name + "Multi" + suffix, name + ".app"]
        return native + [name + "-" + version + ".clap", name + "Multi-" + version + ".clap"].filter { fm.fileExists(atPath: payload.appendingPathComponent($0).path) }
    }
}
struct Suite: Decodable {
    let version: String
    let instruments: [Instrument]
}

let fm = FileManager.default
let home = fm.homeDirectoryForCurrentUser
let clap = home.appendingPathComponent("Library/Audio/Plug-Ins/CLAP")
let apps = home.appendingPathComponent("Applications")
let resources = Bundle.main.resourceURL!
let payload = resources.appendingPathComponent("Payload")
let prefs = UserDefaults.standard
var folder = home.appendingPathComponent("Library/Audio/Plug-Ins/VST3")
var repair = false
var removePrevious = false
let silent = CommandLine.arguments.contains("--yes")

func failure(_ message: String) -> NSError {
    NSError(domain: "Pulso", code: 1, userInfo: [NSLocalizedDescriptionKey: message])
}

// Read on-disk versions directly. NSBundle caches metadata across an upgrade.
func info(_ file: URL) throws -> (id: String, version: String, executable: URL) {
    let plist = file.appendingPathComponent("Contents/Info.plist")
    guard (try file.resourceValues(forKeys: [.isSymbolicLinkKey])).isSymbolicLink != true,
          let data = NSDictionary(contentsOf: plist),
          let id = data["CFBundleIdentifier"] as? String,
          let version = data["CFBundleVersion"] as? String,
          version.range(of: #"^[0-9]+\.[0-9]+\.[0-9]+$"#, options: .regularExpression) != nil,
          let executable = data["CFBundleExecutable"] as? String else {
        throw failure("Cannot identify \(file.path). Check it before installing.")
    }
    return (id, version, file.appendingPathComponent("Contents/MacOS/" + executable))
}

struct Plan {
    let product: Instrument
    let destination: URL
    let installed: String
    let action: String
    var needed: Bool { ["Install", "Update", "Repair"].contains(action) }
    var canRemovePrevious: Bool {
        action == "Update" && product.bundleSuffix?.isEmpty == false &&
            installed.compare(product.version, options: .numeric) == .orderedAscending
    }

    init(_ item: Instrument) throws {
        product = item
        let dir = prefs.string(forKey: "folder." + item.name).map {
            URL(fileURLWithPath: $0, isDirectory: true)
        } ?? folder
        destination = dir
        var versions = [String]()
        var damaged = repair
        for name in item.files {
            let source = try info(payload.appendingPathComponent(name))
            guard source.version == item.version else { throw failure("Incorrect version for " + name) }
            let file = (name.hasSuffix(".app") ? apps : (name.hasSuffix(".clap") ? clap : dir)).appendingPathComponent(name)
            if !fm.fileExists(atPath: file.path) { damaged = true; continue }
            let local = try info(file)
            guard local.id == source.id else { throw failure("Cannot replace unrelated " + file.path) }
            versions.append(local.version)
            if !fm.isExecutableFile(atPath: local.executable.path) { damaged = true }
        }
        let highest = versions.max { $0.compare($1, options: .numeric) == .orderedAscending }
        installed = highest ?? "—"
        if highest == nil { action = "Install" }
        else if installed.compare(item.version, options: .numeric) == .orderedDescending { action = "Newer" }
        else if versions.contains(where: { $0 != item.version }) { action = "Update" }
        else { action = damaged ? "Repair" : "Current" }
    }

    func install() throws {
        for name in product.files {
            let parent = name.hasSuffix(".app") ? apps : (name.hasSuffix(".clap") ? clap : destination)
            let file = parent.appendingPathComponent(name)
            try fm.createDirectory(at: parent, withIntermediateDirectories: true)
            let stage = parent.appendingPathComponent(".pulso-" + UUID().uuidString)
            defer { try? fm.removeItem(at: stage) }
            try fm.copyItem(at: payload.appendingPathComponent(name), to: stage)
            if fm.fileExists(atPath: file.path) {
                _ = try fm.replaceItemAt(file, withItemAt: stage, options: .usingNewMetadataOnly)
            } else {
                try fm.moveItem(at: stage, to: file)
            }
        }
        guard try Plan(product).action == "Current" else {
            throw failure("Check the installation of " + product.name)
        }
        if removePrevious, canRemovePrevious, let first = product.versionedSince {
            let suffix = installed.compare(first, options: .numeric) == .orderedAscending ? "" : "-" + installed
            for mode in ["", "Multi"] {
                let stem = product.name + mode + suffix
                let old = destination.appendingPathComponent(stem + ".vst3")
                if let local = try? info(old), local.version == installed,
                   local.id == "music." + product.name.lowercased() + "." + stem + ".vst3" {
                    try fm.trashItem(at: old, resultingItemURL: nil)
                }
            }
        }
    }
}

func run() throws {
    let suite = try JSONDecoder().decode(Suite.self, from: Data(contentsOf: resources.appendingPathComponent("pulso-suite.json")))
    let names = Set(suite.instruments.map { $0.name })
    var excluded = Set(prefs.stringArray(forKey: "excluded") ?? [])
    var args = CommandLine.arguments.dropFirst().makeIterator()
    while let option = args.next() {
        switch option {
        case "--yes": break
        case "--repair": repair = true
        case "--remove-previous": removePrevious = true
        case "--only":
            guard let list = args.next() else { throw failure("Missing instrument list") }
            let selected = Set(list.components(separatedBy: ","))
            guard selected.isSubset(of: names) else { throw failure("Unknown instrument") }
            excluded = excluded.subtracting(names).union(names.subtracting(selected))
        case "--vst3-dir":
            guard let path = args.next(), path.hasPrefix("/") else { throw failure("Expected absolute path") }
            folder = URL(fileURLWithPath: path, isDirectory: true)
        default: throw failure("Unknown option " + option)
        }
    }
    if !silent {
        let app = NSApplication.shared
        app.setActivationPolicy(.regular)
        app.activate(ignoringOtherApps: true)
    }
    while true {
        let plans = try suite.instruments.map { try Plan($0) }
        if !silent {
            let dialog = NSAlert()
            dialog.messageText = "Pulso Suite  " + suite.version
            dialog.informativeText = "Close your DAW. Each instrument includes stereo and Multi VST3, CLAP when included, plus its app in ~/Applications.\n\nVST3 folder for new instruments\n" + folder.path
            let rows = NSStackView()
            rows.orientation = .vertical
            rows.alignment = .leading
            rows.spacing = 8
            var boxes = [NSButton]()
            for plan in plans {
                let item = plan.product
                let text = "\(item.name)     \(plan.installed)  →  \(item.version)     \(plan.action)"
                let box = NSButton(checkboxWithTitle: text, target: nil, action: nil)
                box.state = excluded.contains(item.name) ? .off : .on
                box.isEnabled = plan.needed
                boxes.append(box)
                rows.addArrangedSubview(box)
            }
            let cleanup = NSButton(checkboxWithTitle: "Remove previous VST3s on update (older projects may need them)",
                                   target: nil, action: nil)
            cleanup.state = removePrevious ? .on : .off
            if plans.contains(where: { $0.canRemovePrevious }) { rows.addArrangedSubview(cleanup) }
            rows.frame.size = rows.fittingSize
            dialog.accessoryView = rows
            dialog.addButton(withTitle: "Install and update")
            dialog.addButton(withTitle: "Choose Folder…")
            dialog.addButton(withTitle: "Cancel")
            let result = dialog.runModal()
            for (box, plan) in zip(boxes, plans) {
                if box.state == .on { excluded.remove(plan.product.name) }
                else { excluded.insert(plan.product.name) }
            }
            if result == .alertSecondButtonReturn {
                let picker = NSOpenPanel()
                picker.canChooseDirectories = true
                picker.canChooseFiles = false
                picker.canCreateDirectories = true
                picker.directoryURL = folder
                if picker.runModal() == .OK, let url = picker.url { folder = url }
                continue
            }
            if result != .alertFirstButtonReturn { return }
            removePrevious = cleanup.state == .on
        }
        repair = false
        for plan in plans where !excluded.contains(plan.product.name) && plan.action != "Newer" {
            if plan.needed { try plan.install() }
            prefs.set(plan.destination.path, forKey: "folder." + plan.product.name)
        }
        prefs.set(Array(excluded), forKey: "excluded")
        prefs.synchronize()
        if !silent {
            let done = NSAlert()
            done.messageText = "Pulso is installed"
            done.informativeText = "Rescan VST3 and CLAP plug-ins in your DAW."
            done.runModal()
        }
        return
    }
}

do { try run() }
catch {
    if silent { FileHandle.standardError.write(Data((error.localizedDescription + "\n").utf8)) }
    else { NSAlert(error: error).runModal() }
    exit(1)
}
