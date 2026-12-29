package se.fjader.android

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.launch
import org.json.JSONObject
import org.mozilla.geckoview.AllowOrDeny
import org.mozilla.geckoview.ContentBlocking
import org.mozilla.geckoview.GeckoResult
import org.mozilla.geckoview.GeckoSession
import org.mozilla.geckoview.GeckoSessionSettings
import org.mozilla.geckoview.WebExtension
import org.mozilla.geckoview.WebRequestError
import org.mozilla.geckoview.WebResponse

/** The window of one web app. New windows that a page opens are stacked on top, and Back closes them. */
class AppWindow(val fj: Fjader, app: WebApp) {
    var app by mutableStateOf(app)
    val pages = mutableStateListOf<Page>()
    val top: Page? get() = pages.lastOrNull()
    var activity: WebAppActivity? = null
    /** The title bar, pulled down by hand. */
    var peek by mutableStateOf(false)
    var painted by mutableStateOf(false)
    var searched = false

    fun start(state: String?) { if (pages.isEmpty()) pages += Page(this).also { it.state = state; it.load(app.address) } }
    fun open(url: String) { pages += Page(this).also { it.load(url) } }
    /** For a window that the engine opens itself. The session has to be returned unopened. */
    fun adopt(url: String?): GeckoSession { val p = Page(this); p.url = url; await(p, 40); return p.session }
    private fun await(p: Page, tries: Int): Unit = fj.later(25) { if (p.session.isOpen || tries == 0) { fj.engine.ublock?.let(p::attachBlocker); pages += p } else await(p, tries - 1) }
    fun drop(p: Page) {
        if (pages.size > 1) { pages.remove(p); fj.later(400) { runCatching { p.session.close() } } } else activity?.finishAndRemoveTask()
    }
    fun close() { pages.forEach { runCatching { it.session.close() } }; pages.clear() }
}

class Page(val window: AppWindow) {
    private val fj = window.fj
    var url by mutableStateOf<String?>(null)
    var title by mutableStateOf("")
    var progress by mutableFloatStateOf(1f)
    var canBack by mutableStateOf(false)
    var secure by mutableStateOf(true)
    var fullscreen by mutableStateOf(false)
    var blocked by mutableIntStateOf(0)
    var action by mutableStateOf<WebExtension.Action?>(null)
    var state: String? = null
    var scrollY = 0
        private set
    private var lastY = 0
    /** The engine first shows an empty page of its own, which does not count as something to see. */
    private var real = false

    var session: GeckoSession by mutableStateOf(create())
        private set

    private fun create() = GeckoSession(GeckoSessionSettings.Builder()
        // Without saved cookies the profile only lives in memory.
        .usePrivateMode(!window.app.keep).contextId(window.app.context)
        .useTrackingProtection(true).suspendMediaWhenInactive(true)
        .displayMode(GeckoSessionSettings.DISPLAY_MODE_STANDALONE)
        .build()).also { s ->
        s.navigationDelegate = Navigation(); s.progressDelegate = Progress(); s.contentDelegate = Content()
        s.promptDelegate = PagePrompts(fj); s.permissionDelegate = PagePermissions(fj)
        s.scrollDelegate = object : GeckoSession.ScrollDelegate {
            override fun onScrollChanged(session: GeckoSession, x: Int, y: Int) { scrollY = y; if (y - lastY > 64) { window.peek = false; lastY = y } else if (y < lastY) lastY = y }
        }
        s.contentBlockingDelegate = object : ContentBlocking.Delegate {
            override fun onContentBlocked(session: GeckoSession, e: ContentBlocking.BlockEvent) { if (e.isBlocking) blocked++ }
        }
    }

    private fun ready(block: () -> Unit) = if (window.app.requireUbo) fj.engine.whenBlocking(block) else fj.engine.whenReady(block)

    fun load(target: String) {
        url = target
        if (session.isOpen) { ready { session.loadUri(target) }; return }
        session.open(fj.engine.runtime)
        fj.engine.ublock?.let(::attachBlocker)
        val saved = state?.let { runCatching { GeckoSession.SessionState.fromString(it) }.getOrNull() }
        ready { if (session.isOpen) { if (saved != null && saved.isNotEmpty()) session.restoreState(saved) else session.loadUri(target) } }
    }

    fun attachBlocker(ext: WebExtension) {
        if (!session.isOpen) return
        session.webExtensionController.setActionDelegate(ext, object : WebExtension.ActionDelegate {
            override fun onBrowserAction(e: WebExtension, s: GeckoSession?, a: WebExtension.Action) { action = a }
            override fun onTogglePopup(e: WebExtension, a: WebExtension.Action) = fj.engine.popup()
            override fun onOpenPopup(e: WebExtension, a: WebExtension.Action) = fj.engine.popup()
        })
        session.webExtensionController.setTabDelegate(ext, object : WebExtension.SessionTabDelegate {
            override fun onCloseTab(e: WebExtension?, s: GeckoSession): GeckoResult<AllowOrDeny> { window.drop(this@Page); return GeckoResult.allow() }
            override fun onUpdateTab(e: WebExtension, s: GeckoSession, d: WebExtension.UpdateTabDetails): GeckoResult<AllowOrDeny> = GeckoResult.allow()
        })
    }

    /** For sites that do not describe themselves as an app. Waits so that a manifest gets the first try. */
    private fun findIcon() {
        val id = window.app.id
        if (fj.icons[id] != null || window.searched || Web.host(url) != window.app.host) return
        window.searched = true
        fj.later(3000) { if (fj.icons[id] == null) fj.scope.launch { fj.finder.site(window.app.address)?.let { if (fj.icons[id] == null) fj.foundIcon(id, it) } } }
    }

    private fun revive() {
        runCatching { session.close() }
        session = create(); progress = 1f; fullscreen = false
        load(url ?: window.app.address)
    }

    private inner class Navigation : GeckoSession.NavigationDelegate {
        override fun onLocationChange(s: GeckoSession, u: String?, p: MutableList<GeckoSession.PermissionDelegate.ContentPermission>, gesture: Boolean) {
            if (u == null || u == "about:blank") return
            url = u; lastY = 0; scrollY = 0
        }
        override fun onCanGoBack(s: GeckoSession, v: Boolean) { canBack = v }
        override fun onLoadRequest(s: GeckoSession, r: GeckoSession.NavigationDelegate.LoadRequest): GeckoResult<AllowOrDeny> {
            if (r.uri.substringBefore(':').lowercase() in INTERNAL) return GeckoResult.allow()
            if (r.hasUserGesture || r.isDirectNavigation) fj.openExternal(r.uri, this@Page)
            return GeckoResult.deny()
        }
        override fun onNewSession(s: GeckoSession, uri: String): GeckoResult<GeckoSession> = GeckoResult.fromValue(window.adopt(uri))
        override fun onLoadError(s: GeckoSession, uri: String?, e: WebRequestError): GeckoResult<String> { progress = 1f; return GeckoResult.fromValue(ErrorPage.build(fj, uri.orEmpty(), e)) }
    }

    private inner class Progress : GeckoSession.ProgressDelegate {
        override fun onPageStart(s: GeckoSession, u: String) { progress = .05f; blocked = 0; real = u != "about:blank" }
        override fun onPageStop(s: GeckoSession, ok: Boolean) { progress = 1f; if (real) { window.painted = true; findIcon() } }
        override fun onProgressChange(s: GeckoSession, p: Int) { progress = p / 100f }
        override fun onSecurityChange(s: GeckoSession, i: GeckoSession.ProgressDelegate.SecurityInformation) { secure = i.isSecure }
        override fun onSessionStateChange(s: GeckoSession, st: GeckoSession.SessionState) { state = st.toString() }
    }

    private inner class Content : GeckoSession.ContentDelegate {
        override fun onTitleChange(s: GeckoSession, t: String?) { title = t.orEmpty() }
        override fun onFullScreen(s: GeckoSession, on: Boolean) { fullscreen = on }
        override fun onCloseRequest(s: GeckoSession) = window.drop(this@Page)
        override fun onFirstContentfulPaint(s: GeckoSession) { if (real) window.painted = true }
        override fun onCrash(s: GeckoSession) = revive()
        override fun onKill(s: GeckoSession) = revive()
        override fun onWebAppManifest(s: GeckoSession, m: JSONObject) {
            val a = window.app; val at = url ?: return
            if (fj.icons[a.id] == null && Web.host(at) == a.host) fj.scope.launch { fj.finder.manifest(at, m)?.let { fj.foundIcon(a.id, it) } }
        }
        override fun onContextMenu(s: GeckoSession, x: Int, y: Int, e: GeckoSession.ContentDelegate.ContextElement) {
            if (e.linkUri != null || e.srcUri != null) fj.link = LinkMenu(e.linkUri, e.srcUri.takeIf { e.type == GeckoSession.ContentDelegate.ContextElement.TYPE_IMAGE }, e.linkText ?: e.altText, this@Page)
        }
        override fun onExternalResponse(s: GeckoSession, r: WebResponse) = fj.download(r)
    }

    private companion object { val INTERNAL = setOf("http", "https", "about", "data", "blob", "javascript", "moz-extension", "resource", "view-source") }
}
