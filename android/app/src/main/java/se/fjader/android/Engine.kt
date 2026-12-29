package se.fjader.android

import android.content.Context
import android.net.ConnectivityManager
import android.net.LinkProperties
import android.net.Network
import android.net.NetworkCapabilities
import android.os.Handler
import android.os.Looper
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import org.mozilla.geckoview.AllowOrDeny
import org.mozilla.geckoview.ContentBlocking
import org.mozilla.geckoview.GeckoPreferenceController
import org.mozilla.geckoview.GeckoResult
import org.mozilla.geckoview.GeckoRuntime
import org.mozilla.geckoview.GeckoRuntimeSettings
import org.mozilla.geckoview.GeckoSession
import org.mozilla.geckoview.WebExtension
import org.mozilla.geckoview.WebExtensionController
import java.io.File
import java.net.Inet4Address

enum class Blocker { Starting, On, Failed }

/** The Firefox engine with strict tracking protection and uBlock Origin. */
class Engine(context: Context, private val fj: Fjader) {
    private val app = context.applicationContext
    private val net = app.getSystemService(ConnectivityManager::class.java)

    /**
     * Some VPNs open IPv6 connections but never deliver the replies, and then every new page hangs for
     * 20 seconds. When the VPN has an IPv4 address, stay on that for as long as it is on.
     */
    private fun ipv4Only(caps: NetworkCapabilities?, link: LinkProperties?) =
        caps?.hasTransport(NetworkCapabilities.TRANSPORT_VPN) == true && link?.linkAddresses.orEmpty().any { it.address is Inet4Address }

    private var v4 = net.activeNetwork.let { ipv4Only(net.getNetworkCapabilities(it), net.getLinkProperties(it)) }

    /** Applies from the engine's very first connection. */
    private fun startConfig() = File(app.filesDir, "engine.yaml").apply { writeText("prefs:\n  network.dns.disableIPv6: $v4\n" + QUIET.entries.joinToString("") { (k, v) -> "  $k: ${if (v is String) "\"$v\"" else v}\n" }) }.absolutePath

    private fun watchNetwork() = net.registerDefaultNetworkCallback(object : ConnectivityManager.NetworkCallback() {
        private var caps: NetworkCapabilities? = null
        private var link: LinkProperties? = null
        override fun onAvailable(n: Network) { caps = null; link = null }
        override fun onCapabilitiesChanged(n: Network, c: NetworkCapabilities) { caps = c; update() }
        override fun onLinkPropertiesChanged(n: Network, l: LinkProperties) { link = l; update() }
        private fun update() {
            if (caps == null || link == null) return
            val now = ipv4Only(caps, link)
            if (now == v4) return
            v4 = now
            GeckoPreferenceController.setGeckoPref("network.dns.disableIPv6", now, GeckoPreferenceController.PREF_BRANCH_USER)
                .accept({ log("IPv4 only: $now") }, { log("could not change IPv6: $it") })
        }
    }, Handler(Looper.getMainLooper()))

    val runtime: GeckoRuntime = GeckoRuntime.create(
        app,
        GeckoRuntimeSettings.Builder()
            .contentBlocking(
                ContentBlocking.Settings.Builder()
                    .enhancedTrackingProtectionLevel(ContentBlocking.EtpLevel.STRICT)
                    .enhancedTrackingProtectionCategory(ContentBlocking.EtpCategory.STRICT)
                    .antiTracking(ContentBlocking.AntiTracking.STRICT)
                    .strictSocialTrackingProtection(true)
                    .cookieBehavior(ContentBlocking.CookieBehavior.ACCEPT_FIRST_PARTY_AND_ISOLATE_OTHERS)
                    .cookieBehaviorPrivateMode(ContentBlocking.CookieBehavior.ACCEPT_FIRST_PARTY_AND_ISOLATE_OTHERS)
                    .cookiePurging(true)
                    .queryParameterStrippingEnabled(true)
                    .queryParameterStrippingPrivateBrowsingEnabled(true)
                    .bounceTrackingProtectionMode(ContentBlocking.BounceTrackingProtectionMode.BOUNCE_TRACKING_PROTECTION_MODE_ENABLED)
                    .safeBrowsing(ContentBlocking.SafeBrowsing.DEFAULT)
                    .build()
            )
            .allowInsecureConnections(GeckoRuntimeSettings.HTTPS_ONLY)
            .globalPrivacyControlEnabled(true)
            .preferredColorScheme(GeckoRuntimeSettings.COLOR_SCHEME_SYSTEM)
            .extensionsProcessEnabled(true)
            .aboutConfigEnabled(false)
            .consoleOutput(false)
            .webManifest(true)
            .configFilePath(startConfig())
            .build()
    )

    var ublock: WebExtension? = null
        private set
    var state by mutableStateOf(Blocker.Starting)
        private set
    var version by mutableStateOf<String?>(null)
        private set
    var defaultAction by mutableStateOf<WebExtension.Action?>(null)
    private var ready = false
    private val waiting = ArrayDeque<() -> Unit>()

    private val strict = ArrayDeque<() -> Unit>()

    /** The first page waits for the blocker, so that nothing slips through. */
    fun whenReady(block: () -> Unit) { if (ready) block() else waiting += block }
    /** For apps that require uBlock Origin. Never runs if the extension fails to start. */
    fun whenBlocking(block: () -> Unit) { if (state == Blocker.On) block() else strict += block }

    private fun markReady() {
        if (ready) return
        ready = true
        while (waiting.isNotEmpty()) waiting.removeFirst()()
    }

    fun start() {
        log("IPv4 only at start: $v4")
        watchNetwork()
        // Pages follow when the phone switches between light and dark.
        app.registerComponentCallbacks(object : android.content.ComponentCallbacks {
            override fun onConfigurationChanged(c: android.content.res.Configuration) = runtime.configurationChanged(c)
            @Deprecated("Deprecated in Java") override fun onLowMemory() {}
        })
        // Asks the engine itself, so the log shows what really applies.
        QUIET.keys.forEach { k -> GeckoPreferenceController.getGeckoPref(k).accept({ p -> if (p?.value != QUIET[k]) log("not quiet: $k = ${p?.value}") }, { log("pref $k: $it") }) }
        val c = runtime.webExtensionController
        c.promptDelegate = object : WebExtensionController.PromptDelegate {
            // Only uBlock may be installed, nothing that a web page asks for.
            override fun onInstallPromptRequest(ext: WebExtension, p: Array<String>, o: Array<String>, d: Array<String>) =
                (ext.id == UBLOCK_ID).also { log("install prompt ${ext.id}: $it") }.let { GeckoResult.fromValue(WebExtension.PermissionPromptResponse(it, it, false)) }

            override fun onUpdatePrompt(ext: WebExtension, p: Array<String>, o: Array<String>, d: Array<String>): GeckoResult<AllowOrDeny> {
                val r = GeckoResult<AllowOrDeny>()
                fj.ask(Ask.Confirm(fj.s(R.string.ubo_more), (p + o).joinToString("\n"), fj.s(R.string.allow), fj.s(R.string.deny),
                    { r.complete(AllowOrDeny.ALLOW) }, { r.complete(AllowOrDeny.DENY) }))
                return r
            }

            override fun onOptionalPrompt(ext: WebExtension, p: Array<String>, o: Array<String>, d: Array<String>): GeckoResult<AllowOrDeny> {
                val r = GeckoResult<AllowOrDeny>()
                fj.ask(Ask.Confirm(fj.s(R.string.ubo_more), (p + o).joinToString("\n"), fj.s(R.string.allow), fj.s(R.string.deny),
                    { r.complete(AllowOrDeny.ALLOW) }, { r.complete(AllowOrDeny.DENY) }))
                return r
            }
        }
        c.setAddonManagerDelegate(object : WebExtensionController.AddonManagerDelegate {
            override fun onInstalled(ext: WebExtension) = log("installed ${ext.id}")
            override fun onReady(ext: WebExtension) = log("ready ${ext.id}")
            override fun onInstallationFailed(ext: WebExtension?, e: WebExtension.InstallException) = log("installation failed: code ${e.code}")
        })
        // The first installation can be slow. Let pages through after a while, but only call it
        // a failure when the engine says so.
        fj.later(12_000) { if (!ready) { log("uBlock is slow, letting pages through"); markReady() } }
        c.list().accept({ list ->
            log("extensions at start: ${list?.map { it.id }}")
            val found = list?.firstOrNull { it.id == UBLOCK_ID }
            if (found != null) attach(found, true) else install()
        }, { e -> log("listing failed: $e"); install() })
    }

    private fun log(s: String) { android.util.Log.i("Fjader", s) }

    private fun install() {
        val f = File(app.filesDir, "ublock.xpi")
        runCatching { app.assets.open("ublock.xpi").use { i -> f.outputStream().use { i.copyTo(it) } } }
        log("installing uBlock, ${f.length()} bytes")
        runtime.webExtensionController.install("file://${f.absolutePath}").accept({ ext ->
            f.delete()
            if (ext != null) attach(ext, false)
        }, { e ->
            android.util.Log.e("Fjader", "uBlock could not be installed", e)
            state = Blocker.Failed
            markReady()
        })
    }

    private fun attach(ext: WebExtension, update: Boolean) {
        ublock = ext
        state = Blocker.On
        version = ext.metaData.version
        ext.setActionDelegate(object : WebExtension.ActionDelegate {
            override fun onBrowserAction(e: WebExtension, s: GeckoSession?, a: WebExtension.Action) { defaultAction = a }
            override fun onTogglePopup(e: WebExtension, a: WebExtension.Action) = popup()
            override fun onOpenPopup(e: WebExtension, a: WebExtension.Action) = popup()
        })
        ext.tabDelegate = object : WebExtension.TabDelegate {
            override fun onNewTab(e: WebExtension, d: WebExtension.CreateTabDetails): GeckoResult<GeckoSession> {
                fj.popup = null
                return GeckoResult.fromValue(fj.host?.page?.adopt(d.url))
            }
            override fun onOpenOptionsPage(e: WebExtension) {
                fj.popup = null
                e.metaData.optionsPageUrl?.let { u -> fj.host?.page?.open(u) }
            }
        }
        fj.everyPage().forEach { it.attachBlocker(ext) }
        markReady()
        while (strict.isNotEmpty()) strict.removeFirst()()
        if (update) runtime.webExtensionController.update(ext).accept({ if (it != null) attach(it, false) }, { })
    }

    fun popup(): GeckoResult<GeckoSession> {
        val s = GeckoSession()
        s.open(runtime)
        s.contentDelegate = object : GeckoSession.ContentDelegate {
            override fun onCloseRequest(session: GeckoSession) { fj.popup = null }
        }
        fj.popup = s
        return GeckoResult.fromValue(s)
    }

    companion object {
        const val UBLOCK_ID = "uBlock0@raymondhill.net"

        /** Mozilla telemetry, crash reports and studies. All of it is off before the engine starts. */
        private val QUIET = mapOf<String, Any>(
            "toolkit.telemetry.enabled" to false, "toolkit.telemetry.unified" to false, "toolkit.telemetry.server" to "", "toolkit.telemetry.archive.enabled" to false,
            "toolkit.telemetry.user_characteristics_ping.opt-out" to true, "toolkit.telemetry.dap_enabled" to false, "toolkit.telemetry.dap.leader.url" to "", "toolkit.telemetry.dap.helper.url" to "",
            "toolkit.coverage.opt-out" to true, "toolkit.coverage.endpoint.base" to "", "datareporting.healthreport.uploadEnabled" to false, "datareporting.policy.dataSubmissionEnabled" to false,
            "dom.private-attribution.submission.enabled" to false, "breakpad.reportURL" to "", "app.normandy.enabled" to false, "app.shield.optoutstudies.enabled" to false,
            // Requests to Mozilla about country and connection.
            "browser.region.update.enabled" to false, "browser.region.network.url" to "", "network.connectivity-service.enabled" to false, "network.captive-portal-service.enabled" to false,
        )
    }
}
