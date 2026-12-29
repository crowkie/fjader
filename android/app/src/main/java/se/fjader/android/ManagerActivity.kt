package se.fjader.android

import android.content.Intent
import android.graphics.Bitmap
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.expandVertically
import androidx.compose.animation.shrinkVertically
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class ManagerActivity : HostActivity() {
    var editing by mutableStateOf<WebApp?>(null)
    private val saveTo = registerForActivityResult(ActivityResultContracts.CreateDocument("application/json")) { it?.let(fj::export) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { FjaderTheme { Manager(fj, this) } }
        // Warm the engine up once the list is on screen, so that the first app opens quickly.
        fj.later(700) { fj.engine }
        fj.updater.start()
        if (savedInstanceState == null) shared(intent)
    }

    override fun onNewIntent(intent: Intent) { super.onNewIntent(intent); shared(intent) }

    /** A link shared from another browser becomes a new app. */
    private fun shared(i: Intent) {
        if (i.action != Intent.ACTION_SEND) return
        val url = Regex("https?://\\S+").find(i.getStringExtra(Intent.EXTRA_TEXT).orEmpty())?.value?.takeIf(Web::valid) ?: return
        create(url, i.getStringExtra(Intent.EXTRA_SUBJECT).orEmpty().take(40))
    }

    fun create(url: String = "", name: String = "") { editing = WebApp(WebApp.newId(), name, url, WebApp.newId()) }
    fun export() { if (fj.apps.isEmpty()) fj.say(R.string.nothing_to_export) else saveTo.launch("fjader-apps.json") }
    fun import() = pickFiles(arrayOf("application/json", "text/plain", "application/octet-stream"), false) { l -> l.firstOrNull()?.let(fj::import) }
    fun language() { if (Build.VERSION.SDK_INT >= 33) runCatching { startActivity(Intent(Settings.ACTION_APP_LOCALE_SETTINGS, Uri.parse("package:$packageName"))) } }
    fun about() = fj.ask(Ask.Confirm(getString(R.string.app_name), getString(R.string.about_text, BuildConfig.VERSION_NAME, org.mozilla.geckoview.BuildConfig.MOZILLA_VERSION, fj.engine.version ?: "…"), getString(R.string.ok), null, {}, {}))
}

@Composable
private fun Manager(fj: Fjader, act: ManagerActivity) {
    val c = MaterialTheme.colorScheme
    Box(Modifier.fillMaxSize().background(c.background)) {
        AnimatedContent(act.editing, transitionSpec = {
            if (targetState != null) (fadeIn(tween(300, easing = Ease)) + scaleIn(tween(450, easing = Enter), .86f) + slideInVertically(tween(450, easing = Enter)) { it / 24 }) togetherWith fadeOut(tween(160))
            else (fadeIn(tween(260, easing = Ease)) + scaleIn(tween(350, easing = Enter), .97f)) togetherWith (fadeOut(tween(180)) + scaleOut(tween(260, easing = Ease), .9f) + slideOutVertically(tween(260, easing = Ease)) { it / 24 })
        }, contentKey = { it?.id }, label = "page") { e -> if (e == null) AppList(fj, act) else Editor(fj, act, e) }
        NoteBar(fj, Modifier.align(Alignment.BottomCenter).navigationBarsPadding().imePadding().padding(bottom = if (act.editing == null) 96.dp else 84.dp))
        if (fj.host === act) fj.asks.firstOrNull()?.let { a -> key(a) { AskDialog(a) { fj.asks.remove(a) } } }
    }
}

@Composable
private fun AppList(fj: Fjader, act: ManagerActivity) {
    val c = MaterialTheme.colorScheme
    var find by remember { mutableStateOf("") }
    var menu by remember { mutableStateOf(false) }
    // Rows rise in once when the list opens, not every time one scrolls into view.
    var fresh by remember { mutableStateOf(true) }
    LaunchedEffect(Unit) { delay(900); fresh = false }
    val shown = fj.apps.filter { find.isBlank() || (it.name + " " + it.address).contains(find.trim(), true) }
    Box(Modifier.fillMaxSize().glow()) {
        Column(Modifier.fillMaxSize().statusBarsPadding()) {
            Row(Modifier.fillMaxWidth().padding(20.dp, 14.dp, 16.dp, 14.dp), verticalAlignment = Alignment.CenterVertically) {
                FeatherLogo(44.dp, Modifier.enter(0))
                Text(stringResource(R.string.app_name), Modifier.weight(1f).padding(start = 14.dp), c.onBackground, fontSize = 26.sp, fontWeight = FontWeight.Bold)
                Box {
                    GlyphButton(Paths.menu, stringResource(R.string.more)) { menu = true }
                    DropdownMenu(menu, { menu = false }, shape = RoundedCornerShape(20.dp), containerColor = c.surfaceContainer) {
                        @Composable fun item(t: Int, i: androidx.compose.ui.graphics.vector.ImageVector, go: () -> Unit) = DropdownMenuItem({ Text(stringResource(t)) }, { menu = false; go() }, leadingIcon = { Glyph(i, null) })
                        item(R.string.import_apps, Paths.fetch) { act.import() }; item(R.string.export_apps, Paths.up) { act.export() }
                        if (Build.VERSION.SDK_INT >= 33) item(R.string.language, Paths.globe) { act.language() }
                        item(R.string.update_check, Paths.reload) { fj.lookForUpdate() }
                        DropdownMenuItem({ Text(stringResource(R.string.update_auto)) }, { fj.updater.updateAuto(!fj.updater.auto) }, leadingIcon = { if (fj.updater.auto) Glyph(Paths.check, null, c.primary) })
                        item(R.string.about, Paths.info) { act.about() }
                    }
                }
            }
            UpdateCard(fj)
            if (fj.apps.isEmpty()) Empty(act) else LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp, 4.dp, 16.dp, 120.dp + WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding())) {
                item("find") {
                    TextField(find, { find = it }, Modifier.fillMaxWidth().then(if (fresh) Modifier.enter(0) else Modifier), placeholder = { Text(stringResource(R.string.search)) }, leadingIcon = { Glyph(Paths.search, null, c.onSurfaceVariant) }, singleLine = true, shape = RoundedCornerShape(20.dp),
                        colors = TextFieldDefaults.colors(focusedContainerColor = c.surfaceContainerHighest, unfocusedContainerColor = c.surfaceContainerLow, focusedIndicatorColor = Color.Transparent, unfocusedIndicatorColor = Color.Transparent), keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search))
                }
                item("head") {
                    Column(Modifier.padding(6.dp, 22.dp, 6.dp, 12.dp).then(if (fresh) Modifier.enter(1) else Modifier)) {
                        Text(stringResource(if (shown.isEmpty()) R.string.no_matches else R.string.web_apps), color = c.onBackground, fontSize = 19.sp, fontWeight = FontWeight.Bold)
                        Text(stringResource(if (shown.isEmpty()) R.string.try_other else R.string.hint), color = c.onSurfaceVariant, fontSize = 14.sp)
                    }
                }
                itemsIndexed(shown, { _, a -> a.id }) { i, a -> AppRow(fj, act, a, i == 0, i == shown.lastIndex, Modifier.animateItem().then(if (fresh) Modifier.enter(i + 2) else Modifier)) }
            }
        }
        // The one main action gets the larger gesture: the plus turns as the button squeezes.
        Morph({ act.create() }, Modifier.align(Alignment.BottomEnd).navigationBarsPadding().padding(20.dp).size(68.dp).shadow(10.dp, RoundedCornerShape(22.dp), ambientColor = Sky, spotColor = Sky), stringResource(R.string.create_app), 22.dp, 14.dp, .9f, logo = true) { p ->
            val r by animateFloatAsState(if (p) 90f else 0f, tween(500, easing = Spring), label = "plus")
            Glyph(Paths.add, stringResource(R.string.create_app), Feather, 32.dp, Modifier.graphicsLayer { rotationZ = r })
        }
    }
}

/** Shown while a newer version is waiting. */
@Composable
private fun UpdateCard(fj: Fjader) {
    val c = MaterialTheme.colorScheme; val u = fj.updater
    var last by remember { mutableStateOf(u.release) }
    LaunchedEffect(u.release) { u.release?.let { last = it } }
    AnimatedVisibility(u.step != Updater.Step.Idle, enter = fadeIn(tween(300, easing = Ease)) + expandVertically(tween(450, easing = Enter)), exit = fadeOut(tween(180)) + shrinkVertically(tween(260, easing = Ease))) {
        val p by animateFloatAsState(if (u.step == Updater.Step.Installing) 1f else if (u.step == Updater.Step.Loading) u.progress else 0f, tween(200), label = "update")
        Column(Modifier.padding(16.dp, 0.dp, 16.dp, 12.dp).fillMaxWidth().clip(RoundedCornerShape(24.dp)).background(c.surfaceContainerHighest)) {
            Row(Modifier.padding(18.dp, 14.dp, 14.dp, 14.dp), Arrangement.spacedBy(14.dp), Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(stringResource(R.string.update_found, last?.version.orEmpty()), color = c.onSurface, fontSize = 16.sp, fontWeight = FontWeight.SemiBold)
                    Text(when (u.step) { Updater.Step.Loading -> stringResource(R.string.update_loading, (u.progress * 100).toInt()); Updater.Step.Installing -> stringResource(R.string.update_installing); else -> stringResource(R.string.update_hint) }, color = c.onSurfaceVariant, fontSize = 13.sp, lineHeight = 18.sp)
                }
                if (u.step == Updater.Step.Found) MainButton(stringResource(R.string.update_now)) { fj.update() }
            }
            Box(Modifier.fillMaxWidth(p.coerceIn(0f, 1f)).height(4.dp).background(Logo))
        }
    }
}

@Composable
private fun Empty(act: ManagerActivity) = Column(Modifier.fillMaxSize().padding(32.dp).padding(bottom = 90.dp), Arrangement.Center, Alignment.CenterHorizontally) {
    FeatherLogo(104.dp, Modifier.enter(0).hop(true, 1))
    Text(stringResource(R.string.empty_title), Modifier.padding(top = 26.dp).enter(1), MaterialTheme.colorScheme.onBackground, fontSize = 24.sp, fontWeight = FontWeight.Bold)
    Text(stringResource(R.string.empty_text), Modifier.padding(top = 8.dp, bottom = 26.dp).enter(2), MaterialTheme.colorScheme.onSurfaceVariant, textAlign = TextAlign.Center)
    MainButton(stringResource(R.string.create_app), Modifier.enter(3)) { act.create() }
    PlainButton(stringResource(R.string.import_apps), Paths.fetch, Modifier.padding(top = 12.dp).enter(4)) { act.import() }
}

@Composable
private fun AppRow(fj: Fjader, act: ManagerActivity, a: WebApp, first: Boolean, last: Boolean, m: Modifier) {
    val c = MaterialTheme.colorScheme; val src = remember { MutableInteractionSource() }; val p by src.collectIsPressedAsState()
    var menu by remember { mutableStateOf(false) }; var launching by remember { mutableStateOf(false) }
    val s by animateFloatAsState(if (p) .9f else 1f, tween(350, easing = Spring), label = "logo")
    LaunchedEffect(launching) { if (launching) { delay(1400); launching = false } }
    val t = if (first) 24.dp else 5.dp; val b = if (last) 24.dp else 5.dp
    val shared = fj.sharing(a)
    Box(m.padding(bottom = 2.dp)) {
        Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(t, t, b, b)).background(c.surfaceContainerLow).combinedClickable(src, ripple(), onLongClick = { menu = true }) { launching = true; fj.launch(a) }.padding(16.dp, 13.dp, 10.dp, 13.dp), verticalAlignment = Alignment.CenterVertically) {
            AppIcon(a.name, fj.icons[a.id], 46.dp, Modifier.graphicsLayer { scaleX = s; scaleY = s }.hop(launching))
            Column(Modifier.weight(1f).padding(horizontal = 16.dp)) {
                Text(a.name, color = c.onSurface, fontSize = 17.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                Text(a.host + if (shared.isNotEmpty()) " · " + stringResource(R.string.shared_with, shared.joinToString { it.name }) else "", color = c.onSurfaceVariant, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            GlyphButton(Paths.edit, stringResource(R.string.edit), plain = true) { act.editing = a }
        }
        DropdownMenu(menu, { menu = false }, shape = RoundedCornerShape(20.dp), containerColor = c.surfaceContainer) {
            DropdownMenuItem({ Text(stringResource(R.string.pin)) }, { menu = false; fj.pin(a) }, leadingIcon = { Glyph(Paths.home, null) })
            DropdownMenuItem({ Text(stringResource(R.string.open_browser)) }, { menu = false; fj.openOutside(a.address) }, leadingIcon = { Glyph(Paths.out, null) })
            DropdownMenuItem({ Text(stringResource(R.string.edit)) }, { menu = false; act.editing = a }, leadingIcon = { Glyph(Paths.edit, null) })
            DropdownMenuItem({ Text(stringResource(R.string.remove), color = c.error) }, { menu = false; fj.askRemove(a) {} }, leadingIcon = { Glyph(Paths.trash, null, c.error) })
        }
    }
}

fun Fjader.askRemove(a: WebApp, done: () -> Unit) = ask(Ask.Confirm(s(R.string.remove_title, a.name), s(if (sharing(a).isEmpty()) R.string.remove_own else R.string.remove_shared), s(R.string.remove), s(R.string.cancel), { remove(a); done() }, {}))

@Composable
private fun Editor(fj: Fjader, act: ManagerActivity, start: WebApp) {
    val c = MaterialTheme.colorScheme; val scope = rememberCoroutineScope()
    val exists = remember { fj.apps.any { it.id == start.id } }
    var name by remember { mutableStateOf(start.name) }; var address by remember { mutableStateOf(start.address) }
    var profile by remember { mutableStateOf(start.profile) }; var keep by remember { mutableStateOf(start.keep) }
    var ubo by remember { mutableStateOf(start.requireUbo) }; var bar by remember { mutableStateOf(start.showAddress) }
    var icon by remember { mutableStateOf<Bitmap?>(fj.icons[start.id]) }
    var busy by remember { mutableStateOf(false) }; var missing by remember { mutableStateOf(false) }
    val spare = remember { WebApp.newId() }
    val full = Web.complete(address)
    val leave = { act.editing = null }
    BackHandler { leave() }

    suspend fun look(find: suspend () -> Bitmap?): Boolean { busy = true; val b = find(); busy = false; if (b != null) { icon = b; missing = false } else missing = true; return b != null }
    fun save() {
        val title = name.trim().ifEmpty { Web.host(full).substringBeforeLast('.').substringAfterLast('.').replaceFirstChar(Char::uppercase) }
        val a = start.copy(name = title, address = full, profile = profile, keep = keep, requireUbo = ubo, showAddress = bar)
        try {
            a.check()
            if (exists || icon != null) { fj.save(a.copy(autoIcon = icon == null), icon); leave(); if (!exists) fj.pin(a); return }
        } catch (e: Invalid) { fj.say(e.text); return }
        // A new app without a picture asks the site for one first, so the home screen gets the right icon.
        scope.launch {
            look { fj.finder.site(full) }
            try { fj.save(a.copy(autoIcon = icon == null), icon); leave(); fj.pin(a) } catch (e: Invalid) { fj.say(e.text) }
        }
    }

    Column(Modifier.fillMaxSize().background(c.background).glow(.8f).statusBarsPadding().imePadding()) {
        Row(Modifier.fillMaxWidth().padding(16.dp, 14.dp), Arrangement.spacedBy(14.dp), Alignment.CenterVertically) {
            GlyphButton(Paths.back, stringResource(R.string.back)) { leave() }
            Text(stringResource(if (exists) R.string.edit_app else R.string.new_app), color = c.onBackground, fontSize = 22.sp, fontWeight = FontWeight.Bold)
        }
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = 16.dp).padding(bottom = 16.dp), Arrangement.spacedBy(14.dp)) {
            Group(Modifier.enter(0)) {
                val colors = TextFieldDefaults.colors(focusedContainerColor = c.surfaceContainerHighest, unfocusedContainerColor = Color.Transparent, focusedIndicatorColor = Color.Transparent, unfocusedIndicatorColor = Color.Transparent)
                TextField(address, { address = it }, Modifier.fillMaxWidth(), label = { Text(stringResource(R.string.address)) }, placeholder = { Text("example.org") }, singleLine = true, colors = colors, keyboardOptions = KeyboardOptions(KeyboardCapitalization.None, false, KeyboardType.Uri, ImeAction.Next))
                Divider()
                TextField(name, { name = it.take(90) }, Modifier.fillMaxWidth(), label = { Text(stringResource(R.string.name)) }, singleLine = true, colors = colors, keyboardOptions = KeyboardOptions(KeyboardCapitalization.Sentences, imeAction = ImeAction.Done))
            }
            Group(Modifier.enter(1)) {
                Row(Modifier.fillMaxWidth().padding(18.dp), Arrangement.spacedBy(18.dp), Alignment.CenterVertically) {
                    // A new picture pops in, and hops while Fjäder is looking for it.
                    key(icon) {
                        val t = remember { Animatable(.6f) }; LaunchedEffect(Unit) { t.animateTo(1f, tween(450, easing = Spring)) }
                        AppIcon(name.ifBlank { Web.host(full) }, icon, 76.dp, Modifier.graphicsLayer { scaleX = t.value; scaleY = t.value; alpha = ((t.value - .6f) * 4).coerceIn(0f, 1f) }.hop(busy, 30))
                    }
                    Column(Modifier.weight(1f), Arrangement.spacedBy(8.dp)) {
                        PlainButton(stringResource(if (busy) R.string.fetching else R.string.fetch), Paths.fetch, Modifier.fillMaxWidth(), !busy) { if (Web.valid(full)) scope.launch { look { fj.finder.site(full) } } else fj.say(R.string.bad_address) }
                        PlainButton(stringResource(R.string.choose_image), Paths.image, Modifier.fillMaxWidth(), !busy) {
                            act.pickFiles(arrayOf("image/*"), false) { l -> l.firstOrNull()?.let { u -> scope.launch {
                                val b = withContext(Dispatchers.IO) { runCatching { decodeIcon(act.contentResolver.openInputStream(u)!!.use { it.readNBytes(2 * 1024 * 1024 + 1) }) }.getOrNull() }
                                if (b != null) { icon = b; missing = false } else fj.say(R.string.bad_image)
                            } } }
                        }
                        if (icon != null) PlainButton(stringResource(R.string.reset_icon), Paths.reset, Modifier.fillMaxWidth(), !busy) { icon = null }
                    }
                }
                if (missing && icon == null) Column(Modifier.padding(18.dp, 0.dp, 18.dp, 16.dp)) {
                    Text(stringResource(R.string.no_icon), color = c.onSurfaceVariant, fontSize = 13.sp)
                    val host = Uri.parse(full).host.orEmpty()
                    // As on the desktop, a third party is only asked about public sites, and only after a yes.
                    if (host.matches(Regex("(?:[a-z0-9-]+[.])+[a-z]{2,63}")) && host.substringAfterLast('.') !in setOf("localhost", "local", "lan", "home", "corp", "internal", "test", "arpa", "invalid"))
                        TextButton({ fj.ask(Ask.Confirm(fj.s(R.string.ddg_title), fj.s(R.string.ddg_text, host), fj.s(R.string.fetch), fj.s(R.string.cancel), { scope.launch { if (!look { fj.finder.duckduckgo(full) }) fj.say(R.string.ddg_none) } }, {})) }) { Text(stringResource(R.string.ddg)) }
                }
            }
            Group(Modifier.enter(2)) {
                var open by remember { mutableStateOf(false) }
                val others = fj.apps.filter { it.id != start.id }.groupBy { it.profile }
                val options = buildList {
                    if (start.profile !in others) add(start.profile to fj.s(R.string.separate)) else add(spare to fj.s(R.string.new_separate))
                    others.forEach { (id, l) -> add(id to fj.s(if (id == profile) R.string.shared_with else R.string.share_with, l.joinToString { it.name })) }
                }
                Box {
                    Row(Modifier.fillMaxWidth().clickable { open = true }.padding(18.dp, 13.dp), verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text(stringResource(R.string.profile), fontSize = 16.sp, color = c.onSurface)
                            Text(options.firstOrNull { it.first == profile }?.second.orEmpty(), color = c.primary, fontSize = 14.sp)
                            Text(stringResource(R.string.profile_hint), color = c.onSurfaceVariant, fontSize = 13.sp)
                        }
                        val r by animateFloatAsState(if (open) 180f else 0f, tween(350, easing = Spring), label = "arrow")
                        Glyph(Paths.down, null, m = Modifier.graphicsLayer { rotationZ = r })
                    }
                    DropdownMenu(open, { open = false }, shape = RoundedCornerShape(20.dp), containerColor = c.surfaceContainer) {
                        options.forEach { (id, t) -> DropdownMenuItem({ Text(t) }, { open = false; profile = id; others[id]?.let { keep = it.first().keep } }, trailingIcon = if (id == profile) ({ Glyph(Paths.check, null, c.primary) }) else null) }
                    }
                }
                Divider()
                SwitchRow(stringResource(R.string.keep), stringResource(R.string.keep_hint), keep) { keep = it }
                Divider()
                SwitchRow(stringResource(R.string.require), stringResource(R.string.require_hint), ubo) { ubo = it }
                Divider()
                SwitchRow(stringResource(R.string.show_address), stringResource(R.string.show_address_hint), bar) { bar = it }
            }
            if (exists) PlainButton(stringResource(R.string.remove), Paths.trash, Modifier.fillMaxWidth().enter(3), tint = c.error) { fj.askRemove(start, leave) }
        }
        MainButton(stringResource(if (exists) R.string.save else R.string.create), Modifier.fillMaxWidth().padding(16.dp, 10.dp).navigationBarsPadding(), !busy && address.isNotBlank()) { save() }
    }
}
