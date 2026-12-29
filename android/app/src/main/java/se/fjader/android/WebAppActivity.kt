package se.fjader.android

import android.annotation.SuppressLint
import android.app.ActivityManager
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.view.MotionEvent
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import kotlinx.coroutines.delay
import org.mozilla.geckoview.BasicSelectionActionDelegate
import org.mozilla.geckoview.GeckoSession
import org.mozilla.geckoview.GeckoView
import org.mozilla.geckoview.PanZoomController
import kotlin.math.abs

/** One window per app, with its own place among the recent apps. */
class WebAppActivity : HostActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val app = fj.apps.firstOrNull { it.id == intent.data?.schemeSpecificPart }
        if (app == null) { startActivity(Intent(this, ManagerActivity::class.java)); fj.say(R.string.removed_app); finishAndRemoveTask(); return }
        val w = fj.windows.getOrPut(app.id) { AppWindow(fj, app) }
        w.activity = this; page = w
        w.start(savedInstanceState?.getString("state"))
        setContent {
            val icon = fj.icons[w.app.id]
            LaunchedEffect(w.app.name, icon) { @Suppress("DEPRECATION") setTaskDescription(ActivityManager.TaskDescription(w.app.name, icon)) }
            FjaderTheme { WebAppScreen(fj, w, this) }
        }
        if (!fj.pullHintSeen) fj.later(2500) { fj.pullHintSeen = true; if (fj.note == null) fj.say(R.string.pull_hint) }
    }

    override fun onStart() { super.onStart(); page?.top?.let { if (it.session.isOpen) it.session.setActive(true) } }
    override fun onStop() { super.onStop(); page?.pages?.forEach { if (it.session.isOpen) it.session.setActive(false) } }
    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        // Android limits how much a window may leave behind.
        page?.takeIf { it.app.keep }?.pages?.firstOrNull()?.state?.takeIf { it.length < 200_000 }?.let { outState.putString("state", it) }
    }
    override fun onDestroy() {
        page?.let { w -> if (isFinishing && w.activity === this) { fj.windows.remove(w.app.id, w); w.close() } }
        super.onDestroy()
    }
}

/** Notices when a page is pulled down past its top. */
@SuppressLint("ViewConstructor", "ClickableViewAccessibility")
class PullView(ctx: Context, private val atTop: () -> Boolean, private val onPull: () -> Unit) : GeckoView(ctx) {
    private var x = 0f; private var y = 0f; private var can = false; private var touch = 0L
    override fun onTouchEvent(e: MotionEvent): Boolean {
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                x = e.x; y = e.y; can = false; touch = e.downTime; val now = touch
                requestFocus()
                onTouchEventForDetailResult(e).accept { d ->
                    if (d != null && touch == now) can = atTop() && d.handledResult() != PanZoomController.INPUT_RESULT_HANDLED_CONTENT && d.scrollableDirections() and PanZoomController.SCROLLABLE_FLAG_TOP == 0
                }
                return true
            }
            MotionEvent.ACTION_MOVE -> if (can && e.y - y > 80 * resources.displayMetrics.density && abs(e.x - x) < (e.y - y) / 2) { can = false; onPull() }
            MotionEvent.ACTION_POINTER_DOWN, MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> { can = false; if (e.actionMasked != MotionEvent.ACTION_POINTER_DOWN) touch = 0 }
        }
        return super.onTouchEvent(e)
    }
}

@Composable
private fun WebAppScreen(fj: Fjader, w: AppWindow, act: WebAppActivity) {
    val c = MaterialTheme.colorScheme
    val page = w.top ?: return
    var view by remember { mutableStateOf<GeckoView?>(null) }
    var protection by remember { mutableStateOf(false) }
    val full = page.fullscreen
    // Away from the app's own site, for example to sign in, the address always shows where you are.
    val away = page.url != null && Web.host(page.url) != w.app.host
    val fixed = !full && (w.app.showAddress || away)
    val shown = fixed || (w.peek && !full)
    val y by animateFloatAsState(if (shown) 0f else 1f, tween(if (shown) 450 else 260, easing = if (shown) Spring else Ease), label = "bar")
    val cover = c.background.toArgb()

    LaunchedEffect(view, page.session) {
        val v = view ?: return@LaunchedEffect; val s = page.session; val ctrl = fj.engine.runtime.webExtensionController
        if (v.session === s) return@LaunchedEffect
        v.session?.let { it.setActive(false); if (it.isOpen) ctrl.setTabActive(it, false); v.releaseSession() }
        s.selectionActionDelegate = BasicSelectionActionDelegate(act)
        v.coverUntilFirstPaint(cover); v.setSession(s); s.setActive(true)
        if (s.isOpen) ctrl.setTabActive(s, true)
    }
    LaunchedEffect(full) {
        val i = WindowCompat.getInsetsController(act.window, act.window.decorView)
        i.systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        if (full) i.hide(WindowInsetsCompat.Type.systemBars()) else i.show(WindowInsetsCompat.Type.systemBars())
    }
    LaunchedEffect(w.peek, protection) { if (w.peek && !protection) { delay(6000); w.peek = false } }
    BackHandler(page.canBack || w.pages.size > 1) { if (page.canBack) page.session.goBack() else w.drop(page) }
    BackHandler(w.peek && !fixed) { w.peek = false }
    BackHandler(full) { page.session.exitFullScreen() }

    Box(Modifier.fillMaxSize().background(c.background)) {
        Box(Modifier.fillMaxSize().then(if (full) Modifier else Modifier.systemBarsPadding().padding(top = if (fixed) 60.dp else 0.dp)).imePadding()) {
            AndroidView({ PullView(it, { (w.top?.scrollY ?: 0) <= 0 }) { w.peek = true }.also { v -> v.coverUntilFirstPaint(cover); view = v } }, Modifier.fillMaxSize(), onRelease = { it.releaseSession() })
        }
        Opening(fj, w)
        if (y < .99f) Row(Modifier.graphicsLayer { translationY = -y * size.height; alpha = (1.2f - y).coerceIn(0f, 1f) }.fillMaxWidth()
            .then(if (fixed) Modifier else Modifier.shadow(12.dp, RoundedCornerShape(bottomStart = 24.dp, bottomEnd = 24.dp)).clip(RoundedCornerShape(bottomStart = 24.dp, bottomEnd = 24.dp)))
            .background(c.background).glow().statusBarsPadding().height(60.dp).padding(horizontal = 12.dp), Arrangement.spacedBy(8.dp), Alignment.CenterVertically) {
            AppIcon(w.app.name, fj.icons[w.app.id], 34.dp)
            Column(Modifier.weight(1f).padding(horizontal = 6.dp)) {
                Text(w.app.name, color = c.onSurface, fontWeight = FontWeight.Bold, fontSize = 15.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                Text(Web.host(page.url), color = if (page.secure) c.onSurfaceVariant else c.error, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.StartEllipsis)
            }
            GlyphButton(Paths.reload, stringResource(R.string.reload)) { w.peek = false; page.session.reload() }
            GlyphButton(Paths.shield, stringResource(R.string.protection)) { protection = true }
            GlyphButton(Paths.home, stringResource(R.string.home)) { w.peek = false; page.load(w.app.address) }
        }
        val p by animateFloatAsState(page.progress, tween(260, easing = Ease), label = "p"); val pa by animateFloatAsState(if (page.progress >= 1f) 0f else 1f, tween(if (page.progress >= 1f) 420 else 120), label = "pa")
        if (pa > .01f && !full) Box(Modifier.statusBarsPadding().padding(top = if (shown) 60.dp else 0.dp).fillMaxWidth(p.coerceIn(0f, 1f)).height(3.dp).graphicsLayer { alpha = pa }.clip(RoundedCornerShape(50)).background(Logo))
        NoteBar(fj, Modifier.align(Alignment.BottomCenter).systemBarsPadding().padding(bottom = 16.dp))
        if (fj.host === act) {
            if (protection) Protection(fj, page) { protection = false }
            fj.link?.takeIf { it.page.window === w }?.let { LinkSheet(fj, act, it) }
            fj.popup?.let { BlockerPopup(it) { fj.popup = null } }
            fj.asks.firstOrNull()?.let { a -> key(a) { AskDialog(a) { fj.asks.remove(a) } } }
        }
    }
}

/** The app's icon hops until the page has something to show. */
@Composable
private fun Opening(fj: Fjader, w: AppWindow) {
    val c = MaterialTheme.colorScheme
    val stopped = w.app.requireUbo && fj.engine.state == Blocker.Failed
    var late by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) { delay(8000); late = true }
    val wait = stopped || (!w.painted && !(late && !w.app.requireUbo))
    val a by animateFloatAsState(if (wait) 1f else 0f, tween(260, easing = Ease), label = "open")
    if (a < .01f) return
    Column(Modifier.fillMaxSize().graphicsLayer { alpha = a }.background(c.background).glow().padding(40.dp), Arrangement.Center, Alignment.CenterHorizontally) {
        AppIcon(w.app.name, fj.icons[w.app.id], 92.dp, Modifier.hop(wait && !stopped, 40))
        Text(w.app.name, Modifier.padding(top = 22.dp).enter(1), c.onBackground, fontSize = 22.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center)
        if (stopped) { Text(stringResource(R.string.ubo_failed), Modifier.padding(top = 10.dp), c.error); Text(stringResource(R.string.ubo_required), Modifier.padding(top = 8.dp), c.onSurfaceVariant, textAlign = TextAlign.Center) }
        else if (fj.engine.state == Blocker.Starting) Text(stringResource(R.string.ubo_starting), Modifier.padding(top = 8.dp), c.onSurfaceVariant)
    }
}

@Composable
private fun Line(i: ImageVector, text: String, onClick: (() -> Unit)? = null) = Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp).clip(RoundedCornerShape(17.dp)).then(if (onClick != null) Modifier.clickable(onClick = onClick) else Modifier).heightIn(min = 54.dp).padding(horizontal = 14.dp), Arrangement.spacedBy(16.dp), Alignment.CenterVertically) {
    Glyph(i, null, MaterialTheme.colorScheme.primary); Text(text, fontSize = 16.sp)
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun Sheet(close: () -> Unit, content: @Composable ColumnScope.() -> Unit) = ModalBottomSheet(close, sheetState = rememberModalBottomSheetState(true), shape = RoundedCornerShape(topStart = 32.dp, topEnd = 32.dp), containerColor = MaterialTheme.colorScheme.surfaceContainerLow) { content(); Spacer(Modifier.height(14.dp)) }

@Composable
private fun Protection(fj: Fjader, page: Page, close: () -> Unit) = Sheet(close) {
    val e = fj.engine
    Text(Web.host(page.url), Modifier.padding(horizontal = 26.dp, vertical = 6.dp), fontSize = 22.sp, fontWeight = FontWeight.Bold)
    Line(Paths.shield, stringResource(if (page.secure) R.string.encrypted else R.string.not_encrypted))
    Line(Paths.shield, stringResource(R.string.trackers, page.blocked))
    when (e.state) {
        Blocker.Starting -> Line(Paths.shield, stringResource(R.string.ubo_starting))
        Blocker.Failed -> Line(Paths.shield, stringResource(R.string.ubo_failed))
        Blocker.On -> {
            Line(Paths.shield, stringResource(R.string.ubo_blocked, page.action?.badgeText?.ifBlank { null } ?: "0"))
            Line(Paths.out, stringResource(R.string.ubo_open)) { close(); (e.defaultAction?.let { d -> page.action?.withDefault(d) ?: d } ?: page.action)?.click() }
        }
    }
}

@Composable
private fun LinkSheet(fj: Fjader, act: WebAppActivity, l: LinkMenu) {
    val close = { fj.link = null }
    Sheet(close) {
        Text(l.text?.ifBlank { null } ?: l.link ?: l.image.orEmpty(), Modifier.padding(horizontal = 26.dp, vertical = 8.dp), MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 2, overflow = TextOverflow.Ellipsis)
        val u = l.link ?: l.image ?: return@Sheet
        Line(Paths.copy, stringResource(R.string.copy_link)) { close(); act.getSystemService(ClipboardManager::class.java).setPrimaryClip(ClipData.newPlainText(null, u)) }
        Line(Paths.up, stringResource(R.string.share_link)) { close(); act.startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, u), null)) }
        if (Web.isWeb(u)) Line(Paths.out, stringResource(R.string.open_browser)) { close(); fj.openOutside(u) }
    }
}

@Composable
private fun BlockerPopup(s: GeckoSession, close: () -> Unit) {
    DisposableEffect(s) { onDispose { if (s.isOpen) s.close() } }
    Sheet(close) { Box(Modifier.fillMaxWidth().height(440.dp)) { key(s) { AndroidView({ GeckoView(it).apply { setViewBackend(GeckoView.BACKEND_TEXTURE_VIEW); setSession(s) } }, Modifier.fillMaxSize(), onRelease = { it.releaseSession() }) } } }
}
