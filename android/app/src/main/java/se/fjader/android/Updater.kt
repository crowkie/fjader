package se.fjader.android

import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import android.net.Uri
import android.provider.Settings
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

/** Finds newer releases on GitHub and installs them. Android only accepts a file signed with the same key as this app. */
class Updater(private val app: Context, private val repo: String, private val prefix: String) {
    enum class Step { Idle, Found, Loading, Installing }
    class Release(val version: String, val url: String, val sha256: String, val size: Long)

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private val prefs = app.getSharedPreferences("updates", Context.MODE_PRIVATE)
    private val installer = app.packageManager.packageInstaller
    private val mine = app.packageManager.getPackageInfo(app.packageName, 0).versionName.orEmpty()

    var step by mutableStateOf(Step.Idle)
        private set
    var release by mutableStateOf<Release?>(null)
        private set
    var progress by mutableFloatStateOf(0f)
        private set
    var onFail: () -> Unit = {}
    var auto by mutableStateOf(prefs.getBoolean("auto", true))
        private set
    fun updateAuto(v: Boolean) { auto = v; prefs.edit().putBoolean("auto", v).apply() }

    init { now = this }

    /** At most once a day, and only if the user has not turned it off. */
    fun start(found: () -> Unit = {}) {
        if (auto && step == Step.Idle && System.currentTimeMillis() - prefs.getLong("last", 0) > 20 * 3600_000L) check { if (it == true) found() }
    }

    /** Answers true for a newer version, false when this one is the latest and null when GitHub could not be reached. */
    fun check(done: (Boolean?) -> Unit) {
        if (step != Step.Idle) return done(true)
        scope.launch {
            val r = withContext(Dispatchers.IO) { runCatching { latest() } }
            if (r.isFailure) return@launch done(null)
            if (step == Step.Idle) { release = r.getOrNull(); if (release != null) step = Step.Found }
            // A version that was found is looked up again next time, so that it is not forgotten.
            if (release == null) prefs.edit().putLong("last", System.currentTimeMillis()).apply()
            done(release != null)
        }
    }

    private fun latest(): Release? {
        val c = open("https://api.github.com/repos/$repo/releases?per_page=50")
        val all = JSONArray(c.inputStream.use { it.readNBytes(4 shl 20) }.toString(Charsets.UTF_8))
        val here = parse(mine) ?: return null
        return (0 until all.length()).map(all::getJSONObject).filter { !it.optBoolean("draft") && !it.optBoolean("prerelease") && it.optString("tag_name").startsWith(prefix) }.mapNotNull { o ->
            val name = o.getString("tag_name").removePrefix(prefix); val v = parse(name) ?: return@mapNotNull null
            val files = o.getJSONArray("assets")
            val f = (0 until files.length()).map(files::getJSONObject).firstOrNull { it.getString("name").endsWith(".apk") } ?: return@mapNotNull null
            val sum = f.optString("digest").removePrefix("sha256:"); val url = f.getString("browser_download_url")
            if (sum.length != 64 || !url.startsWith("https://github.com/$repo/releases/download/")) null else v to Release(name, url, sum, f.getLong("size"))
        }.filter { it.first > here }.maxByOrNull { it.first }?.second
    }

    /** 1.2.3 as one number that can be compared. */
    private fun parse(v: String): Long? = Regex("(\\d{1,4})\\.(\\d{1,4})(?:\\.(\\d{1,4}))?").matchEntire(v)?.groupValues?.drop(1)?.fold(0L) { n, p -> n * 10_000 + (p.toLongOrNull() ?: 0) }

    private fun open(url: String) = (URL(url).openConnection() as HttpURLConnection).apply {
        connectTimeout = 10_000; readTimeout = 30_000; useCaches = false
        setRequestProperty("User-Agent", "Updater"); setRequestProperty("Accept", if ("api." in url) "application/vnd.github+json" else "*/*")
        if (responseCode != 200) { disconnect(); throw IOException("HTTP $responseCode") }
    }

    /** Android asks once whether this app may install anything at all. */
    val allowed: Boolean get() = app.packageManager.canRequestPackageInstalls()
    fun permission() = Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:${app.packageName}"))

    fun install() {
        val r = release ?: return
        if (step != Step.Found) return
        step = Step.Loading; progress = 0f
        scope.launch {
            val ok = withContext(Dispatchers.IO) { runCatching { fetch(r) }.onFailure { android.util.Log.w("Updater", "update failed", it) }.isSuccess }
            if (!ok) { step = Step.Found; onFail() } else if (step == Step.Loading) step = Step.Installing
        }
    }

    private fun fetch(r: Release) {
        installer.mySessions.forEach { s -> runCatching { installer.abandonSession(s.sessionId) } }
        val id = installer.createSession(PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL).apply {
            setAppPackageName(app.packageName); setSize(r.size)
            setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED)
        })
        try {
            installer.openSession(id).use { s ->
                val sum = MessageDigest.getInstance("SHA-256"); var got = 0L
                s.openWrite("app.apk", 0, r.size).use { out ->
                    open(r.url).inputStream.use { from ->
                        val b = ByteArray(1 shl 16)
                        while (true) {
                            val n = from.read(b); if (n < 0) break
                            got += n; if (got > r.size) throw IOException("too long")
                            out.write(b, 0, n); sum.update(b, 0, n); progress = got.toFloat() / r.size
                        }
                    }
                    s.fsync(out)
                }
                if (got != r.size || sum.digest().joinToString("") { "%02x".format(it) } != r.sha256) throw IOException("checksum differs")
                s.commit(PendingIntent.getBroadcast(app, id, Intent(app, UpdateReceiver::class.java), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE).intentSender)
            }
        } catch (e: Exception) { runCatching { installer.abandonSession(id) }; throw e }
    }

    fun answer(i: Intent) {
        when (i.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE)) {
            PackageInstaller.STATUS_SUCCESS -> { step = Step.Idle; release = null }
            PackageInstaller.STATUS_PENDING_USER_ACTION -> {
                step = Step.Installing
                @Suppress("DEPRECATION") i.getParcelableExtra<Intent>(Intent.EXTRA_INTENT)?.let { q -> runCatching { app.startActivity(q.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) }.onFailure { step = Step.Found; onFail() } }
            }
            PackageInstaller.STATUS_FAILURE_ABORTED -> step = Step.Found
            else -> { android.util.Log.w("Updater", "install failed: ${i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE)}"); step = Step.Found; onFail() }
        }
    }

    companion object { @Volatile var now: Updater? = null; private set }
}

/** Android's answer to an installation. */
class UpdateReceiver : BroadcastReceiver() {
    override fun onReceive(c: Context, i: Intent) { Updater.now?.answer(i) }
}
