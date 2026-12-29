package se.fjader.android

import android.content.ActivityNotFoundException
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.content.pm.ShortcutInfo
import android.content.pm.ShortcutManager
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.drawable.Icon
import android.net.Uri
import android.os.Handler
import android.os.Looper
import android.provider.MediaStore
import android.util.Base64
import android.webkit.MimeTypeMap
import android.webkit.URLUtil
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import org.mozilla.geckoview.GeckoSession
import org.mozilla.geckoview.WebResponse
import java.io.ByteArrayOutputStream
import java.io.File
import java.util.UUID
import java.util.concurrent.Executors

class Invalid(val text: Int) : Exception()

/** One web app. The fields and rules match fjader/core.py on the desktop. */
data class WebApp(
    val id: String, val name: String, val address: String, val profile: String, val keep: Boolean = true,
    val requireUbo: Boolean = false, val showAddress: Boolean = false, val autoIcon: Boolean = false,
    /** Settings that only the desktop uses. They are kept so that a backup can travel both ways. */
    val desktop: String = "{}",
) {
    val host get() = Web.host(address)
    /** Apps with the same profile share cookies and logins. All others are kept apart. */
    val context get() = "fjader-$profile"

    fun check() = apply {
        if (!ID.matches(id) || !ID.matches(profile)) throw Invalid(R.string.not_backup)
        if (name.isBlank() || name.length > 90 || name.any { Character.getType(it) in HIDDEN }) throw Invalid(R.string.bad_name)
        if (!Web.valid(address)) throw Invalid(R.string.bad_address)
    }

    fun json(): JSONObject {
        val o = JSONObject().put("id", id).put("name", name).put("address", address).put("profile", profile)
            .put("width", 1200).put("height", 820).put("modern_header", true).put("browser", "firefox")
        val d = JSONObject(desktop); d.keys().forEach { o.put(it, d.get(it)) }
        return o.put("keep", keep).put("require_ubo", requireUbo).put("auto_icon", autoIcon).put("show_address", showAddress)
    }

    companion object {
        private val ID = Regex("[0-9a-f]{32}")
        private val HIDDEN = setOf(Character.CONTROL, Character.FORMAT, Character.LINE_SEPARATOR, Character.PARAGRAPH_SEPARATOR, Character.PRIVATE_USE, Character.UNASSIGNED).map { it.toInt() }
        private val DESKTOP = listOf("width", "height", "modern_header", "browser")
        fun newId() = UUID.randomUUID().toString().replace("-", "")

        fun parse(o: JSONObject): WebApp {
            fun text(k: String) = o.opt(k) as? String ?: throw Invalid(R.string.not_backup)
            fun flag(k: String, d: Boolean) = if (o.has(k)) o.get(k) as? Boolean ?: throw Invalid(R.string.not_backup) else d
            val rest = JSONObject(); DESKTOP.forEach { if (o.has(it)) rest.put(it, o.get(it)) }
            return WebApp(text("id"), text("name"), text("address"), text("profile"), flag("keep", true), flag("require_ubo", false), flag("show_address", false), flag("auto_icon", false), rest.toString()).check()
        }
    }
}

object Web {
    fun host(url: String?) = url?.let { Uri.parse(it).host }?.lowercase()?.removePrefix("www.").orEmpty()
    fun isWeb(url: String) = url.startsWith("https://", true) || url.startsWith("http://", true)
    fun complete(text: String) = text.trim().let { if ("://" !in it && '.' in it.substringBefore('/')) "https://$it" else it }
    fun valid(url: String): Boolean {
        if (!isWeb(url) || url.any { it.isWhitespace() || it < ' ' || it == '\\' || it == '\u007f' || it.isSurrogate() }) return false
        val u = Uri.parse(url)
        return !u.host.isNullOrEmpty() && u.userInfo == null && u.port != 0
    }
    /** Same site, allowing for www and an upgrade to HTTPS, never the other way around. */
    fun allowed(from: String, to: String): Boolean {
        val a = Uri.parse(from); val b = Uri.parse(to)
        if (!isWeb(to) || (a.scheme == "https" && b.scheme != "https")) return false
        return host(from) == host(to) && (a.port.takeIf { it > 0 && it != 443 && it != 80 } == b.port.takeIf { it > 0 && it != 443 && it != 80 })
    }
}

data class LinkMenu(val link: String?, val image: String?, val text: String?, val page: Page)
class Note(val text: String, val label: String? = null, val run: () -> Unit = {})

/** Everything Fjäder remembers. Lives as long as the process. */
class Fjader private constructor(private val app: Context) {
    private val main = Handler(Looper.getMainLooper())
    private val io = Executors.newSingleThreadExecutor()
    private val net = Executors.newCachedThreadPool()
    private val dir = File(app.filesDir, "apps").apply { mkdirs() }
    private val prefs = app.getSharedPreferences("fjader", Context.MODE_PRIVATE)
    private val shortcuts = app.getSystemService(ShortcutManager::class.java)
    val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)

    val apps = mutableStateListOf<WebApp>()
    val icons = mutableStateMapOf<String, Bitmap>()
    val windows = mutableStateMapOf<String, AppWindow>()
    val asks = mutableStateListOf<Ask>()
    var note by mutableStateOf<Note?>(null)
    var link by mutableStateOf<LinkMenu?>(null)
    var popup by mutableStateOf<GeckoSession?>(null)
    var host by mutableStateOf<HostActivity?>(null)
    var pullHintSeen: Boolean
        get() = prefs.getBoolean("pull", false)
        set(v) { prefs.edit().putBoolean("pull", v).apply() }

    init {
        dir.listFiles { f -> f.name.endsWith(".json") }.orEmpty().mapNotNullTo(apps) { f -> runCatching { WebApp.parse(JSONObject(f.readText())) }.getOrNull() }
        sort()
        val all = apps.toList()
        io.execute { all.forEach { a -> BitmapFactory.decodeFile(png(a.id).path)?.let(::readable)?.let { b -> main.post { icons.putIfAbsent(a.id, b) } } } }
    }

    val engine by lazy { Engine(app, this).also { it.start() } }
    val finder by lazy { IconFinder(engine) }
    val updater = Updater(app, "crowkie/fjader", "android-").also { it.onFail = { say(R.string.update_failed) } }

    private fun png(id: String) = File(dir, "$id.png")
    private fun sort() = apps.sortBy { it.name.lowercase() }
    fun s(id: Int, vararg a: Any) = (host ?: app).getString(id, *a)
    fun say(id: Int, vararg a: Any) { note = Note(s(id, *a)) }
    fun later(ms: Long, block: () -> Unit) { main.postDelayed(block, ms) }
    fun ask(a: Ask) { asks += a }
    fun everyPage() = windows.values.flatMap { it.pages }
    fun sharing(a: WebApp) = apps.filter { it.id != a.id && it.profile == a.profile }

    // --- Apps ---
    fun save(a: WebApp, icon: Bitmap?) {
        a.check()
        if (sharing(a).any { it.keep != a.keep }) throw Invalid(R.string.bad_keep)
        val old = apps.firstOrNull { it.id == a.id }
        // An open window keeps its old address and profile, so close it when they change.
        if (old != null && (old.address != a.address || old.profile != a.profile || old.keep != a.keep || old.requireUbo != a.requireUbo)) shut(a.id)
        apps.removeAll { it.id == a.id }; apps += a; sort()
        if (icon != null) icons[a.id] = icon else icons.remove(a.id)
        write(a, icon)
        if (old != null && old.profile != a.profile) forget(old)
        windows[a.id]?.app = a
        refreshShortcuts(a)
    }

    private fun write(a: WebApp, icon: Bitmap?) = io.execute {
        val t = File(dir, a.id + ".tmp")
        runCatching { t.writeText(a.json().toString(2)); t.renameTo(File(dir, a.id + ".json")) }
        if (icon == null) png(a.id).delete() else runCatching { png(a.id).writeBytes(bytes(icon)) }
    }

    fun foundIcon(id: String, b: Bitmap) { val a = apps.firstOrNull { it.id == id } ?: return; icons[id] = b; write(a, b); refreshShortcuts(a) }

    fun remove(a: WebApp) {
        shut(a.id)
        apps.removeAll { it.id == a.id }; icons.remove(a.id)
        forget(a)
        shortcuts.disableShortcuts(listOf(a.id), s(R.string.removed_app)); refreshShortcuts(null)
        io.execute { File(dir, a.id + ".json").delete(); png(a.id).delete() }
    }

    /** Clears a profile's logins when no app uses it any longer. */
    private fun forget(a: WebApp) { if (apps.none { it.profile == a.profile }) engine.runtime.storageController.clearDataForSessionContext(a.context) }

    private fun shut(id: String) { windows.remove(id)?.let { w -> w.activity?.finishAndRemoveTask(); w.close() } }

    fun intent(a: WebApp): Intent = Intent(app, WebAppActivity::class.java).setAction(Intent.ACTION_VIEW).setData(Uri.parse("fjader:${a.id}"))
        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NEW_DOCUMENT)

    fun launch(a: WebApp) { host?.startActivity(intent(a)) }

    private fun shortcut(a: WebApp) = ShortcutInfo.Builder(app, a.id).setShortLabel(a.name).setIcon(Icon.createWithAdaptiveBitmap(launcherIcon(a, icons[a.id]))).setIntent(intent(a)).build()

    /** Android asks the user itself before the icon is added. */
    fun pin(a: WebApp) { if (!shortcuts.isRequestPinShortcutSupported || !shortcuts.requestPinShortcut(shortcut(a), null)) say(R.string.pin_unsupported) }

    private fun refreshShortcuts(changed: WebApp?) {
        runCatching {
            shortcuts.dynamicShortcuts = apps.take(minOf(4, shortcuts.maxShortcutCountPerActivity)).map(::shortcut)
            if (changed != null && shortcuts.pinnedShortcuts.any { it.id == changed.id }) shortcuts.updateShortcuts(listOf(shortcut(changed)))
        }
    }

    // --- Backup, the same file as "Export apps…" on the desktop ---
    fun export(to: Uri) {
        val list = apps.map { a -> a.json().apply { icons[a.id]?.let { put("icon", Base64.encodeToString(bytes(it), Base64.NO_WRAP)) } } }
        io.execute {
            val ok = runCatching { app.contentResolver.openOutputStream(to, "wt")!!.use { it.write(JSONObject().put("format", FORMAT).put("version", 1).put("apps", JSONArray(list)).toString(2).toByteArray()) } }.isSuccess
            main.post { if (ok) say(R.string.exported, list.size) else say(R.string.export_failed) }
        }
    }

    fun import(from: Uri) = scope.launch {
        val read = withContext(Dispatchers.IO) {
            runCatching {
                val raw = app.contentResolver.openInputStream(from)!!.use { it.readNBytes(FILE_LIMIT + 1) }
                if (raw.size > FILE_LIMIT) throw Invalid(R.string.not_backup)
                val o = JSONObject(raw.toString(Charsets.UTF_8).removePrefix("\uFEFF"))
                val v = o.opt("version") as? Int
                if (o.optString("format") != FORMAT || v == null) throw Invalid(R.string.not_backup)
                if (v > 1) throw Invalid(R.string.newer_backup)
                val a = o.getJSONArray("apps")
                if (a.length() > 500) throw Invalid(R.string.not_backup)
                List(a.length()) { i -> runCatching { val x = a.getJSONObject(i); WebApp.parse(x) to (x.opt("icon") as? String)?.let { decodeIcon(Base64.decode(it, Base64.DEFAULT)) } }.getOrNull() }
            }
        }
        val all = read.getOrElse { say((it as? Invalid)?.text ?: R.string.not_backup); return@launch }
        var added = 0; var old = 0; var bad = 0
        for (x in all) {
            if (x == null) { bad++; continue }
            if (apps.any { it.id == x.first.id }) { old++; continue }
            // Without an icon, look for one the first time the app is opened.
            runCatching { save(if (x.second == null) x.first.copy(autoIcon = true) else x.first, x.second) }.onSuccess { added++ }.onFailure { bad++ }
        }
        note = Note(listOfNotNull(s(R.string.imported, added), if (old > 0) s(R.string.already, old) else null, if (bad > 0) s(R.string.invalid, bad) else null, if (added > 0) s(R.string.sign_in_again) else null).joinToString(" "))
    }

    // --- Updates ---
    fun lookForUpdate() = updater.check { if (it != true) say(if (it == null) R.string.update_offline else R.string.update_latest) }

    fun update() {
        if (updater.allowed) return updater.install()
        ask(Ask.Confirm(s(R.string.update_allow), s(R.string.update_allow_text), s(R.string.update_settings), s(R.string.cancel), { runCatching { host?.startActivity(updater.permission()) } }, {}))
    }

    // --- Other apps and downloads ---
    fun openOutside(url: String) { runCatching { host?.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)).addCategory(Intent.CATEGORY_BROWSABLE)) }.onFailure { say(R.string.no_app) } }

    fun openExternal(uri: String, from: Page) {
        val i = runCatching { if (uri.startsWith("intent:", true)) Intent.parseUri(uri, Intent.URI_INTENT_SCHEME) else Intent(Intent.ACTION_VIEW, Uri.parse(uri)) }.getOrNull() ?: return
        // A web page may only reach what other apps have opened up to browsers.
        i.addCategory(Intent.CATEGORY_BROWSABLE); i.component = null; i.selector = null; i.flags = Intent.FLAG_ACTIVITY_NEW_TASK
        if (i.data?.scheme?.lowercase() in setOf("file", "content", "fjader")) return
        val fallback = i.getStringExtra("browser_fallback_url")?.takeIf(Web::isWeb)
        i.replaceExtras(null as android.os.Bundle?)
        val no = { if (fallback != null) from.load(fallback) }
        ask(Ask.Confirm(s(R.string.other_app), s(R.string.other_app_text, Web.host(from.url).ifEmpty { from.window.app.name }), s(R.string.open), s(R.string.stay), {
            try { host?.startActivity(i) } catch (e: ActivityNotFoundException) { if (fallback != null) no() else say(R.string.no_app) } catch (e: SecurityException) { say(R.string.no_app) }
        }, no, {}))
    }

    fun download(r: WebResponse) {
        val body = r.body ?: return
        val h = r.headers.entries.associate { it.key.lowercase() to it.value }
        val type = h["content-type"]?.substringBefore(';')?.trim()
        val name = URLUtil.guessFileName(r.uri, h["content-disposition"], type)
        val size = h["content-length"]?.toLongOrNull()?.let { " (" + android.text.format.Formatter.formatShortFileSize(app, it) + ")" }.orEmpty()
        ask(Ask.Confirm(s(R.string.download_title), "$name$size\n${Web.host(r.uri)}", s(R.string.download), s(R.string.cancel), {
            say(R.string.downloading, name)
            r.setReadTimeoutMillis(60_000)
            net.execute {
                val cr = app.contentResolver
                val mime = type ?: MimeTypeMap.getSingleton().getMimeTypeFromExtension(name.substringAfterLast('.', "")) ?: "application/octet-stream"
                val dst = cr.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, ContentValues().apply { put(MediaStore.Downloads.DISPLAY_NAME, name); put(MediaStore.Downloads.MIME_TYPE, mime); put(MediaStore.Downloads.IS_PENDING, 1) })
                val ok = dst != null && runCatching {
                    body.use { i -> cr.openOutputStream(dst)!!.use { i.copyTo(it, 1 shl 16) } }
                    cr.update(dst, ContentValues().apply { put(MediaStore.Downloads.IS_PENDING, 0) }, null, null)
                }.isSuccess
                if (!ok && dst != null) cr.delete(dst, null, null)
                main.post {
                    if (!ok) say(R.string.download_failed, name) else note = Note(s(R.string.downloaded, name), s(R.string.open)) {
                        runCatching { host?.startActivity(Intent(Intent.ACTION_VIEW).setDataAndType(dst, mime).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)) }.onFailure { say(R.string.no_app) }
                    }
                }
            }
        }, { net.execute { runCatching { body.close() } } }))
    }

    private fun bytes(b: Bitmap) = ByteArrayOutputStream().also { b.compress(Bitmap.CompressFormat.PNG, 100, it) }.toByteArray()

    companion object {
        private const val FORMAT = "fjader-apps"
        private const val FILE_LIMIT = 64 * 1024 * 1024
        @Volatile private var one: Fjader? = null
        fun get(c: Context) = one ?: Fjader(c.applicationContext).also { one = it }
    }
}
