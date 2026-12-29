package se.fjader.android

import android.app.DatePickerDialog
import android.app.TimePickerDialog
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.keyframes
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.addPathNodes
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.time.LocalDate
import java.time.LocalTime

// The curves, times and colours are the ones in fjader/motion.css and fjader/palette.py.
val Spring = CubicBezierEasing(.42f, 1.67f, .21f, .9f)
val Ease = CubicBezierEasing(.2f, 0f, 0f, 1f)
val Enter = CubicBezierEasing(.05f, .7f, .1f, 1f)
val Mint = Color(0xFF7CF0D8)
val Sky = Color(0xFF6FB4FF)
val Feather = Color(0xFF0F3177)
val Logo = Brush.linearGradient(listOf(Mint, Sky))
private val LogoPressed = Brush.linearGradient(listOf(Color(0xFF62DCC3), Color(0xFF589FEF)))

private val Dark = darkColorScheme(
    primary = Mint, onPrimary = Feather, primaryContainer = Color(0xFF24508F), onPrimaryContainer = Color(0xFFEDF4FF), secondary = Color(0xFF8FC6FF), onSecondary = Feather, secondaryContainer = Color(0xFF24508F), onSecondaryContainer = Color(0xFFEDF4FF),
    background = Color(0xFF0E1B37), onBackground = Color(0xFFEDF4FF), surface = Color(0xFF0E1B37), onSurface = Color(0xFFEDF4FF), onSurfaceVariant = Color(0xFFA3B3D0),
    surfaceContainerLowest = Color(0xFF0A152C), surfaceContainerLow = Color(0xFF152649), surfaceContainer = Color(0xFF1A2F59), surfaceContainerHigh = Color(0xFF1A2F59), surfaceContainerHighest = Color(0xFF22396A),
    surfaceVariant = Color(0xFF22396A), outline = Color(0xFF8294B5), outlineVariant = Color(0xFF2F4D80), error = Color(0xFFFFB3AD), onError = Color(0xFF361410), inverseSurface = Color(0xFFEDF4FF), inverseOnSurface = Color(0xFF0F2350), inversePrimary = Color(0xFF1C56B8), surfaceTint = Color.Transparent,
)
private val Light = lightColorScheme(
    primary = Color(0xFF1C56B8), onPrimary = Color.White, primaryContainer = Color(0xFFC3DCFB), onPrimaryContainer = Color(0xFF0F2350), secondary = Color(0xFF1A4FAE), onSecondary = Color.White, secondaryContainer = Color(0xFFC3DCFB), onSecondaryContainer = Color(0xFF0F2350),
    background = Color(0xFFEDF4FF), onBackground = Color(0xFF0F2350), surface = Color(0xFFEDF4FF), onSurface = Color(0xFF0F2350), onSurfaceVariant = Color(0xFF4D5F85),
    surfaceContainerLowest = Color.White, surfaceContainerLow = Color.White, surfaceContainer = Color.White, surfaceContainerHigh = Color.White, surfaceContainerHighest = Color(0xFFDCE9FB),
    surfaceVariant = Color(0xFFDCE9FB), outline = Color(0xFF64769A), outlineVariant = Color(0xFFB4C9E8), error = Color(0xFFB3261E), inverseSurface = Color(0xFF0F2350), inverseOnSurface = Color(0xFFEDF4FF), inversePrimary = Mint, surfaceTint = Color.Transparent,
)

@Composable
fun FjaderTheme(content: @Composable () -> Unit) = MaterialTheme(if (isSystemInDarkTheme()) Dark else Light,
    shapes = Shapes(extraSmall = RoundedCornerShape(16.dp), small = RoundedCornerShape(12.dp), medium = RoundedCornerShape(17.dp), large = RoundedCornerShape(20.dp), extraLarge = RoundedCornerShape(28.dp))) { CompositionLocalProvider(LocalContentColor provides MaterialTheme.colorScheme.onSurface, content = content) }

object Paths {
    private fun of(vararg d: String) = ImageVector.Builder("i", 24.dp, 24.dp, 24f, 24f).apply { d.forEach { addPath(addPathNodes(it), stroke = SolidColor(Color.Black), strokeLineWidth = 1.9f, strokeLineCap = StrokeCap.Round, strokeLineJoin = StrokeJoin.Round) } }.build()
    val add = of("M5 12h14M12 5v14"); val edit = of("M4 20l5-1L21 7l-4-4L5 15zM14 6l4 4M5 15l4 4"); val menu = of("M5 7h14M5 12h14M5 17h14"); val search = of("M16 10a6 6 0 1 1-12 0 6 6 0 1 1 12 0M15 15l6 6")
    val shield = of("M12 2l8 3v6q0 7-8 11Q4 18 4 11V5z"); val reset = of("M3 12l6-7h12v14H9zM11 9l6 6M11 15l6-6"); val close = of("M6 6l12 12M18 6L6 18"); val back = of("M15 5l-7 7 7 7"); val check = of("M5 12.500l5 5L19 7")
    val home = of("M4 11l8-7 8 7v9H4zM10 20v-6h4v6"); val reload = of("M19 12a7 7 0 1 1-2.500-5.300L19 9M19 4v5h-5"); val fetch = of("M12 4v11M7 10l5 5 5-5M5 20h14"); val image = of("M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4M15 9h.010"); val out = of("M14 4h6v6M20 4l-10 10M10 5H5v14h14v-5")
    val down = of("M6 9.500l6 6 6-6"); val globe = of("M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M3 12h18M12 3q5 4 5 9t-5 9q-5-4-5-9t5-9"); val trash = of("M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"); val info = of("M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 11v5M12 8h.010"); val up = of("M12 15V4M7 9l5-5 5 5M5 20h14"); val copy = of("M9 9h11v11H9zM5 15H4V4h11v1")
    val feather = ImageVector.Builder("f", 24.dp, 24.dp, 128f, 128f).apply { addPath(addPathNodes("M37 78V60L65 32a22 22 0 0 1 31 31l-6 6H69l12 9-9 9H47l-15 15-6-6 53-53-4-4z"), fill = SolidColor(Color.Black)) }.build()
}

@Composable
fun Glyph(v: ImageVector, label: String?, tint: Color = MaterialTheme.colorScheme.onSurface, size: Dp = 22.dp, m: Modifier = Modifier) = Icon(v, label, m.size(size), tint)

/** Mint from one corner and sky from the other, as in the desktop's title bar. */
fun Modifier.glow(strength: Float = 1f) = drawBehind {
    fun spot(x: Float, c: Color, a: Float) = withTransform({ scale(1f, .42f, Offset(x, 0f)) }) {
        val r = 340.dp.toPx(); drawCircle(Brush.radialGradient(listOf(c.copy(alpha = a * strength), Color.Transparent), Offset(x, 0f), r), r, Offset(x, 0f))
    }
    spot(24.dp.toPx(), Mint, .3f); spot(size.width, Sky, .24f)
}

/** New content rises into place, one item after the other. */
@Composable
fun Modifier.enter(index: Int): Modifier {
    val t = remember { Animatable(0f) }
    LaunchedEffect(Unit) { t.animateTo(1f, tween(450, minOf(index, 7) * 35, Enter)) }
    return graphicsLayer { val v = t.value; alpha = v; translationY = (1 - v) * 18.dp.toPx(); val s = .97f + .03f * v; scaleX = s; scaleY = s }
}

/** The hop an icon makes while its app starts. */
@Composable
fun Modifier.hop(on: Boolean, times: Int = 2): Modifier {
    val y = remember { Animatable(0f) }; val s = remember { Animatable(1f) }; val r = remember { Animatable(0f) }
    LaunchedEffect(on) {
        if (!on) { y.snapTo(0f); s.snapTo(1f); r.snapTo(0f); return@LaunchedEffect }
        repeat(times) {
            coroutineScope {
                launch { y.animateTo(0f, keyframes { durationMillis = 700; 0f at 0 using Ease; 3f at 175 using Ease; -7f at 385 using Ease; 1f at 560 using Ease }) }
                launch { s.animateTo(1f, keyframes { durationMillis = 700; 1f at 0 using Ease; .76f at 175 using Ease; 1.3f at 385 using Ease; .94f at 560 using Ease }) }
                launch { r.animateTo(0f, keyframes { durationMillis = 700; 0f at 0; 0f at 175 using Ease; -6f at 385 using Ease; 2f at 560 using Ease }) }
            }
        }
    }
    return graphicsLayer { translationY = y.value.dp.toPx(); scaleX = s.value; scaleY = s.value; rotationZ = r.value }
}

/** Buttons change shape and shrink a little under the finger. */
@Composable
fun Morph(onClick: () -> Unit, modifier: Modifier = Modifier, label: String? = null, rest: Dp = 17.dp, down: Dp = 9.dp, shrink: Float = .94f, enabled: Boolean = true, logo: Boolean = false, color: Color = MaterialTheme.colorScheme.onSurface.copy(alpha = .08f), content: @Composable BoxScope.(Boolean) -> Unit) {
    val src = remember { MutableInteractionSource() }; val p by src.collectIsPressedAsState()
    val r by animateDpAsState(if (p) down else rest, tween(350, easing = Spring), label = "r"); val s by animateFloatAsState(if (p) shrink else 1f, tween(350, easing = Spring), label = "s")
    val bg by animateColorAsState(if (p && !logo) MaterialTheme.colorScheme.primary.copy(alpha = .4f) else color, tween(200, easing = Ease), label = "c")
    val shape = RoundedCornerShape(r.coerceAtLeast(0.dp))
    Box(modifier.graphicsLayer { scaleX = s; scaleY = s; alpha = if (enabled) 1f else .5f }.clip(shape).then(if (logo) Modifier.background(if (p) LogoPressed else Logo) else Modifier.background(bg))
        .clickable(src, ripple(color = if (logo) Feather else Color.Unspecified), enabled, label, Role.Button, onClick), Alignment.Center) { content(p) }
}

@Composable
fun GlyphButton(v: ImageVector, label: String, m: Modifier = Modifier, plain: Boolean = false, enabled: Boolean = true, onClick: () -> Unit) =
    Morph(onClick, m.size(44.dp), rest = 14.dp, down = 8.dp, enabled = enabled, color = if (plain) Color.Transparent else MaterialTheme.colorScheme.onSurface.copy(alpha = .08f)) { Glyph(v, label) }

@Composable
fun MainButton(text: String, m: Modifier = Modifier, enabled: Boolean = true, onClick: () -> Unit) =
    Morph(onClick, m.height(52.dp), enabled = enabled, logo = true) { Text(text, Modifier.padding(horizontal = 24.dp), Feather, fontWeight = FontWeight.SemiBold, fontSize = 16.sp) }

@Composable
fun PlainButton(text: String, icon: ImageVector? = null, m: Modifier = Modifier, enabled: Boolean = true, tint: Color = MaterialTheme.colorScheme.onSurface, onClick: () -> Unit) =
    Morph(onClick, m.heightIn(min = 46.dp), enabled = enabled) {
        Row(Modifier.padding(horizontal = 16.dp, vertical = 10.dp), Arrangement.spacedBy(10.dp), Alignment.CenterVertically) { if (icon != null) Glyph(icon, null, tint, 20.dp); Text(text, color = tint, fontWeight = FontWeight.Medium) }
    }

/** The thumb grows as it turns on and swells under a press. */
@Composable
fun FeatherSwitch(on: Boolean, src: MutableInteractionSource) {
    val c = MaterialTheme.colorScheme; val p by src.collectIsPressedAsState()
    val x by animateFloatAsState(if (on) 1f else 0f, tween(320, easing = Spring), label = "x"); val g by animateFloatAsState(if (p) 1.12f else if (on) 1f else .7f, tween(300, easing = Spring), label = "g")
    val track by animateColorAsState(if (on) c.primary else c.onSurface.copy(alpha = .08f), tween(200, easing = Ease), label = "t"); val thumb by animateColorAsState(if (on) c.onPrimary else c.onSurface.copy(alpha = .75f), tween(200, easing = Ease), label = "h")
    Canvas(Modifier.size(52.dp, 32.dp).clip(CircleShape).background(track).then(if (on) Modifier else Modifier.border(2.dp, c.onSurface.copy(alpha = .5f), CircleShape))) {
        val r = 12.dp.toPx(); val a = 16.dp.toPx(); drawCircle(thumb, r * g, Offset(a + (size.width - 2 * a) * x, size.height / 2))
    }
}

@Composable
fun SwitchRow(title: String, hint: String, on: Boolean, change: (Boolean) -> Unit) {
    val src = remember { MutableInteractionSource() }
    Row(Modifier.fillMaxWidth().toggleable(on, src, ripple(), role = Role.Switch, onValueChange = change).padding(horizontal = 18.dp, vertical = 13.dp), Arrangement.spacedBy(16.dp), Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) { Text(title, fontSize = 16.sp); Text(hint, color = MaterialTheme.colorScheme.onSurfaceVariant, fontSize = 13.sp, lineHeight = 18.sp) }
        FeatherSwitch(on, src)
    }
}

@Composable
fun Group(m: Modifier = Modifier, content: @Composable ColumnScope.() -> Unit) = Column(m.fillMaxWidth().clip(RoundedCornerShape(24.dp)).background(MaterialTheme.colorScheme.surfaceContainerLow), content = content)
@Composable
fun Divider() = Box(Modifier.fillMaxWidth().height(2.dp).background(MaterialTheme.colorScheme.background))

@Composable
fun AppIcon(name: String, b: android.graphics.Bitmap?, size: Dp, m: Modifier = Modifier) {
    val shape = RoundedCornerShape(size * .26f)
    if (b == null) Box(m.size(size).clip(shape).background(Logo), Alignment.Center) { if (name.isBlank()) Glyph(Paths.feather, null, Color(0xFF123A86), size * .8f) else Text(name.trim().take(1).uppercase(), color = Feather, fontSize = (size.value * .48f).sp, fontWeight = FontWeight.Bold) }
    else Image(b.asImageBitmap(), null, m.size(size).then(if (b.fills()) Modifier.clip(shape) else Modifier), contentScale = ContentScale.Fit)
}

@Composable
fun FeatherLogo(size: Dp, m: Modifier = Modifier) = Box(m.size(size).clip(RoundedCornerShape(size * .26f)).background(Logo), Alignment.Center) { Glyph(Paths.feather, null, Color(0xFF123A86), size) }

@Composable
fun NoteBar(fj: Fjader, m: Modifier) {
    val c = MaterialTheme.colorScheme; var last by remember { mutableStateOf<Note?>(null) }
    LaunchedEffect(fj.note) { fj.note?.let { last = it; delay(3000L + it.text.length * 30); if (fj.note === it) fj.note = null } }
    val a by animateFloatAsState(if (fj.note != null) 1f else 0f, tween(if (fj.note != null) 450 else 200, easing = if (fj.note != null) Spring else Ease), label = "n")
    if (a > .01f) last?.let { n ->
        Row(m.padding(horizontal = 16.dp).graphicsLayer { alpha = a.coerceIn(0f, 1f); translationY = (1 - a) * 40.dp.toPx(); val s = .9f + .1f * a; scaleX = s; scaleY = s }.clip(RoundedCornerShape(17.dp)).background(c.inverseSurface).padding(start = 18.dp, end = 8.dp).heightIn(min = 50.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(n.text, Modifier.weight(1f, false).padding(vertical = 10.dp), c.inverseOnSurface, fontSize = 14.sp)
            if (n.label != null) TextButton({ fj.note = null; n.run() }) { Text(n.label, color = c.inversePrimary) } else Spacer(Modifier.width(10.dp))
        }
    }
}

@Composable
fun AskDialog(a: Ask, gone: () -> Unit) {
    val end: (() -> Unit) -> Unit = { a.once(it); gone() }
    val dismiss = { a.dismiss(); gone() }
    val c = MaterialTheme.colorScheme; val shape = MaterialTheme.shapes.medium
    val no: @Composable () -> Unit = { TextButton(dismiss) { Text(stringResource(R.string.cancel)) } }
    when (a) {
        is Ask.Confirm -> AlertDialog(dismiss, { Button({ end(a.onYes) }) { Text(a.yes) } }, dismissButton = a.no?.let { { TextButton({ end(a.onNo) }) { Text(it) } } },
            title = a.title.ifBlank { null }?.let { { Text(it) } }, text = a.text.ifBlank { null }?.let { { Text(it, Modifier.verticalScroll(rememberScrollState())) } })
        is Ask.Input -> {
            var v by remember { mutableStateOf(a.initial) }
            AlertDialog(dismiss, { Button({ end { a.onOk(v) } }) { Text(stringResource(R.string.ok)) } }, dismissButton = no, title = a.title.ifBlank { null }?.let { { Text(it) } },
                text = { Column(verticalArrangement = Arrangement.spacedBy(12.dp)) { if (a.text.isNotBlank()) Text(a.text); OutlinedTextField(v, { v = it }, shape = shape) } })
        }
        is Ask.Login -> {
            var u by remember { mutableStateOf(a.user) }; var p by remember { mutableStateOf("") }
            AlertDialog(dismiss, { Button({ end { a.onOk(u, p) } }) { Text(stringResource(R.string.sign_in)) } }, dismissButton = no, title = { Text(a.title) },
                text = { Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    if (a.text.isNotBlank()) Text(a.text)
                    if (!a.onlyPassword) OutlinedTextField(u, { u = it }, label = { Text(stringResource(R.string.username)) }, singleLine = true, shape = shape)
                    OutlinedTextField(p, { p = it }, label = { Text(stringResource(R.string.password)) }, singleLine = true, shape = shape, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password))
                } })
        }
        is Ask.Choose -> {
            val sel = remember { mutableStateListOf<String>().apply { addAll(a.options.filter { it.selected && !it.header }.map { it.id }) } }
            AlertDialog(dismiss, { if (a.multiple) Button({ end { a.onOk(sel.toList()) } }) { Text(stringResource(R.string.done)) } }, dismissButton = no, title = a.title.ifBlank { null }?.let { { Text(it) } },
                text = { LazyColumn(Modifier.heightIn(max = 420.dp)) {
                    items(a.options) { o ->
                        if (o.header) Text(o.label, Modifier.padding(top = 14.dp, bottom = 4.dp), c.primary, style = MaterialTheme.typography.labelLarge)
                        else Row(Modifier.fillMaxWidth().clip(shape).clickable(o.enabled) { if (!a.multiple) end { a.onOk(listOf(o.id)) } else if (o.id in sel) sel.remove(o.id) else sel.add(o.id) }.heightIn(min = 48.dp).padding(horizontal = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                            Text(o.label, Modifier.weight(1f), c.onSurface.copy(alpha = if (o.enabled) 1f else .4f), style = MaterialTheme.typography.bodyLarge)
                            if (o.id in sel) Glyph(Paths.check, null, c.primary)
                        }
                    }
                } })
        }
        is Ask.Date -> {
            val ctx = LocalContext.current
            LaunchedEffect(a) {
                val d = runCatching { LocalDate.parse(a.initial.take(10)) }.getOrDefault(LocalDate.now()); val t = runCatching { LocalTime.parse(a.initial.substringAfter('T')) }.getOrDefault(LocalTime.now())
                fun time(prefix: String) = TimePickerDialog(ctx, { _, h, m -> end { a.onOk(prefix + "%02d:%02d".format(java.util.Locale.ROOT, h, m)) } }, t.hour, t.minute, true).apply { setOnCancelListener { dismiss() } }.show()
                if (a.withDate) DatePickerDialog(ctx, { _, y, m, day -> val s = LocalDate.of(y, m + 1, day).toString(); if (a.withTime) time(s + "T") else end { a.onOk(s) } }, d.year, d.monthValue - 1, d.dayOfMonth).apply { setOnCancelListener { dismiss() } }.show()
                else time("")
            }
        }
    }
}
