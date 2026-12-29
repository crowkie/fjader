package se.fjader.android

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.Rect
import android.graphics.RectF
import android.graphics.Shader
import android.net.Uri
import com.caverock.androidsvg.SVG
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull
import org.json.JSONObject
import org.mozilla.geckoview.GeckoWebExecutor
import org.mozilla.geckoview.WebRequest
import org.mozilla.geckoview.WebResponse
import java.net.URI
import kotlin.coroutines.resume
import kotlin.math.pow

private const val LIMIT = 2 * 1024 * 1024

fun decodeIcon(raw: ByteArray): Bitmap? = decode(raw)?.let(::readable)

private fun decode(raw: ByteArray): Bitmap? {
    if (raw.size > LIMIT) return null
    if (raw.take(200).firstOrNull { it > 32 } == '<'.code.toByte()) return drawSvg(raw)
    val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }
    BitmapFactory.decodeByteArray(raw, 0, raw.size, o)
    val big = maxOf(o.outWidth, o.outHeight)
    if (minOf(o.outWidth, o.outHeight) < 16 || big > 8192) return null
    val b = BitmapFactory.decodeByteArray(raw, 0, raw.size, BitmapFactory.Options().apply { inSampleSize = Integer.highestOneBit((big / 256).coerceAtLeast(1)) }) ?: return null
    val m = maxOf(b.width, b.height)
    return if (m > 256) Bitmap.createScaledBitmap(b, 256 * b.width / m, 256 * b.height / m, true) else b
}

/** Tells whether a logo would disappear against the dark list. Same limits as too_dark() in fjader/icons.py. */
private fun tooDark(b: Bitmap): Boolean {
    val k = 64f / maxOf(b.width, b.height, 64); val s = Bitmap.createScaledBitmap(b, (b.width * k).toInt().coerceAtLeast(1), (b.height * k).toInt().coerceAtLeast(1), true)
    val px = IntArray(s.width * s.height); s.getPixels(px, 0, s.width, 0, 0, s.width, s.height)
    var total = 0L; var light = 0L; var solid = 0
    for (p in px) {
        val a = Color.alpha(p); total += a; if (a > 200) solid++
        fun part(v: Int) = (v / 255.0).pow(2.2)
        // Relative luminance. This is a contrast of about 1.7:1 with the list.
        if (.2126 * part(Color.red(p)) + .7152 * part(Color.green(p)) + .0722 * part(Color.blue(p)) > .05) light += a
    }
    // A logo that fills its square brings its own background, so a small light symbol is enough there.
    return total > 0 && (if (solid > .8 * px.size) .03 else .3) * total > light
}

/** Puts a light rounded tile behind a logo that is too dark to see. */
fun readable(b: Bitmap): Bitmap {
    if (!tooDark(b)) return b
    val px = IntArray(b.width * b.height); b.getPixels(px, 0, b.width, 0, 0, b.width, b.height)
    var x0 = b.width; var y0 = b.height; var x1 = 0; var y1 = 0
    px.forEachIndexed { i, p -> if (Color.alpha(p) > 0) { val x = i % b.width; val y = i / b.width; x0 = minOf(x0, x); x1 = maxOf(x1, x + 1); y0 = minOf(y0, y); y1 = maxOf(y1, y + 1) } }
    val n = 256; val out = Bitmap.createBitmap(n, n, Bitmap.Config.ARGB_8888); val c = Canvas(out); val p = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
    p.color = 0xFFEFF3FA.toInt(); c.drawRoundRect(0f, 0f, n.toFloat(), n.toFloat(), n * .225f, n * .225f, p); p.color = Color.BLACK
    val k = n * .7f / maxOf(x1 - x0, y1 - y0); val w = (x1 - x0) * k / 2; val h = (y1 - y0) * k / 2
    c.drawBitmap(b, Rect(x0, y0, x1, y1), RectF(n / 2 - w, n / 2 - h, n / 2 + w, n / 2 + h), p)
    return out
}

/** Draws a static SVG. Nothing outside the file is ever loaded, and entities are refused as on the desktop. */
private fun drawSvg(raw: ByteArray): Bitmap? {
    val text = raw.toString(Charsets.UTF_8)
    if (!text.contains("<svg", true) || Regex("<!ENTITY|<\\?xml-stylesheet|@import|xml:base", RegexOption.IGNORE_CASE).containsMatchIn(text)) return null
    SVG.setInternalEntitiesEnabled(false); SVG.deregisterExternalFileResolver()
    val s = SVG.getFromString(text)
    if (s.documentViewBox == null) { if (s.documentWidth <= 0 || s.documentHeight <= 0) return null; s.setDocumentViewBox(0f, 0f, s.documentWidth, s.documentHeight) }
    s.setDocumentWidth("100%"); s.setDocumentHeight("100%")
    return Bitmap.createBitmap(256, 256, Bitmap.Config.ARGB_8888).also { s.renderToCanvas(Canvas(it), RectF(0f, 0f, 256f, 256f)) }
}

fun Bitmap.fills() = Color.alpha(getPixel(width / 2, height / 16)) == 255 && Color.alpha(getPixel(width / 16, height / 2)) == 255

/** Full 108 dp canvas where the middle is visible. Solid icons continue in their own edge colour. */
fun launcherIcon(a: WebApp, b: Bitmap?): Bitmap {
    val n = 432; val out = Bitmap.createBitmap(n, n, Bitmap.Config.ARGB_8888); val c = Canvas(out); val p = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
    if (b != null) {
        val full = b.fills()
        c.drawColor(if (full) b.getPixel(b.width / 2, b.height / 16) else Color.WHITE)
        val s = if (full) 300f else 200f; val k = s / maxOf(b.width, b.height); val w = b.width * k / 2; val h = b.height * k / 2
        c.drawBitmap(b, null, Rect((n / 2 - w).toInt(), (n / 2 - h).toInt(), (n / 2 + w).toInt(), (n / 2 + h).toInt()), p)
    } else {
        p.shader = LinearGradient(72f, 72f, 320f, 360f, 0xFF7CF0D8.toInt(), 0xFF6FB4FF.toInt(), Shader.TileMode.CLAMP); c.drawPaint(p); p.shader = null
        p.color = 0xFF123A86.toInt(); p.textSize = 170f; p.textAlign = Paint.Align.CENTER; p.isFakeBoldText = true
        c.drawText(a.name.take(1).uppercase(), n / 2f, n / 2f - (p.ascent() + p.descent()) / 2, p)
    }
    return out
}

/** Asks the website itself, without cookies. Mirrors fjader/icons.py. */
class IconFinder(private val engine: Engine) {
    private suspend fun get(url: String, max: Int): Pair<ByteArray, String>? = withTimeoutOrNull(6_000) {
        val r = suspendCancellableCoroutine<WebResponse?> { k ->
            GeckoWebExecutor(engine.runtime).fetch(WebRequest(url), GeckoWebExecutor.FETCH_FLAGS_ANONYMOUS).accept({ k.resume(it) }, { k.resume(null) })
        } ?: return@withTimeoutOrNull null
        val body = r.body ?: return@withTimeoutOrNull null
        if (r.statusCode != 200) { runCatching { body.close() }; return@withTimeoutOrNull null }
        r.setReadTimeoutMillis(5_000)
        withContext(Dispatchers.IO) { runCatching { body.use { it.readNBytes(max) } to r.uri }.getOrNull() }
    }

    private suspend fun image(url: String) = get(url, LIMIT + 1)?.let { (raw, _) -> withContext(Dispatchers.IO) { runCatching { decodeIcon(raw) }.getOrNull() } }
    private fun join(base: String, ref: String) = runCatching { URI(base).resolve(ref.trim().replace(" ", "%20")).toString() }.getOrNull()

    suspend fun duckduckgo(address: String) = image("https://icons.duckduckgo.com/ip3/${Uri.parse(address).host}.ico")

    /** The icons the open page itself points to. The page may load them from any host, so this may too. */
    suspend fun manifest(page: String, m: JSONObject): Bitmap? = best(entries(m).mapNotNull { join(page, it) }.filter { it.startsWith("https://") }.take(4))

    private fun entries(m: JSONObject): List<String> {
        val a = m.optJSONArray("icons") ?: return emptyList()
        return List(a.length()) { a.optJSONObject(it) }.filterNotNull().sortedByDescending { size(it.opt("sizes")?.toString().orEmpty()) }.map { it.optString("src") }.filter { it.isNotEmpty() }
    }
    private fun size(s: String) = if (s == "any") 256 else Regex("\\d+").find(s)?.value?.toIntOrNull()?.let { if (it > 512) 1 else it } ?: 0

    private suspend fun best(urls: List<String>): Bitmap? {
        var top: Bitmap? = null
        for (u in urls) { val b = image(u) ?: continue; if (b.width >= 96) return b; if (b.width > (top?.width ?: 0)) top = b }
        return top
    }

    suspend fun site(address: String): Bitmap? = withTimeoutOrNull(20_000) {
        google(address)?.let { u -> image(u)?.let { return@withTimeoutOrNull it } }
        val u = Uri.parse(address); val origin = "${u.scheme}://${u.encodedAuthority}/"
        // The app's own page first: several sites can share a host, each in a folder of its own.
        links(address, origin)?.let { return@withTimeoutOrNull it }
        if (address != origin) links(origin, origin)?.let { return@withTimeoutOrNull it }
        best(listOf("favicon.ico", "favicon.svg", "apple-touch-icon.png", "favicon-32x32.png", "favicon.png", "icon.svg", "icon.png").map { origin + it })
    }

    private suspend fun links(from: String, origin: String): Bitmap? {
        val (html, page) = get(from, 384 * 1024)?.takeIf { Web.allowed(origin, it.second) } ?: return null
        val tags = TAG.findAll(html.toString(Charsets.UTF_8)).map { t -> ATTR.findAll(t.value).associate { it.groupValues[1].lowercase() to (it.groupValues[2] + it.groupValues[3] + it.groupValues[4]).replace("&amp;", "&") } }.toList()
        fun rel(t: Map<String, String>) = t["rel"].orEmpty().lowercase().split(' ')
        val icons = tags.filter { !it["href"].isNullOrEmpty() && rel(it).any { r -> r == "icon" || r.startsWith("apple-touch-icon") } }
            .sortedByDescending { if ("icon" in rel(it)) size(it["sizes"].orEmpty()) else 180 }.mapNotNull { it["href"] }.take(6)
        val manifest = tags.firstOrNull { "manifest" in rel(it) }?.get("href")?.let { join(page, it) }?.takeIf { Web.allowed(page, it) }
            ?.let { m -> get(m, 256 * 1024)?.let { (raw, at) -> runCatching { entries(JSONObject(raw.toString(Charsets.UTF_8))).mapNotNull { join(at, it) } }.getOrNull() } }.orEmpty().take(4)
        return best((manifest + icons.mapNotNull { join(page, it) }).distinct().filter { Web.allowed(page, it) })
    }

    private companion object {
        val TAG = Regex("<link\\b[^>]*>", RegexOption.IGNORE_CASE)
        val ATTR = Regex("([a-z-]+)\\s*=\\s*(?:\"([^\"]*)\"|'([^']*)'|([^\\s>]+))", RegexOption.IGNORE_CASE)
        val GOOGLE = mapOf("calendar" to "calendar_2020q4", "drive" to "drive_2020q4", "docs" to "docs_2020q4", "sheets" to "sheets_2020q4", "slides" to "slides_2020q4", "forms" to "forms_2020q4", "meet" to "meet_2020q4",
            "chat" to "chat_2020q4", "keep" to "keep_2020q4", "contacts" to "contacts_2022", "photos" to "photos", "classroom" to "classroom", "groups" to "groups", "sites" to "sites_2020q4", "voice" to "voice_2020q4", "maps" to "maps")
        val DOCS = mapOf("document" to "docs", "spreadsheets" to "sheets", "presentation" to "slides", "forms" to "forms")
        /** Fixed logos for Google apps, whose own pages answer with a sign-in page. */
        fun google(address: String): String? {
            val u = Uri.parse(address); val h = u.host.orEmpty().lowercase(); val first = u.pathSegments.firstOrNull().orEmpty()
            if (h == "mail.google.com") return "https://ssl.gstatic.com/ui/v1/icons/mail/rfr/gmail.ico"
            val key = if (h == "docs.google.com") DOCS[first] ?: "docs" else if (h == "www.google.com" && first == "maps") "maps" else h.removeSuffix(".google.com").takeIf { it != h }
            return GOOGLE[key]?.let { "https://www.gstatic.com/images/branding/product/2x/${it}_96dp.png" }
        }
    }
}
