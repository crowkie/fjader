package se.fjader.android

import android.text.TextUtils
import android.util.Base64
import org.mozilla.geckoview.WebRequestError as E

object ErrorPage {
    fun build(fj: Fjader, uri: String, e: E): String {
        val host = "<b>" + TextUtils.htmlEncode(Web.host(uri).ifEmpty { uri.take(80) }) + "</b>"
        val (head, body) = when (e.code) {
            E.ERROR_UNKNOWN_HOST -> fj.s(R.string.e_host) to fj.s(R.string.e_host_t, host)
            E.ERROR_OFFLINE -> fj.s(R.string.e_offline) to fj.s(R.string.e_offline_t, host)
            E.ERROR_NET_TIMEOUT, E.ERROR_CONNECTION_REFUSED, E.ERROR_NET_RESET, E.ERROR_NET_INTERRUPT -> fj.s(R.string.e_contact) to fj.s(R.string.e_contact_t, host)
            E.ERROR_HTTPS_ONLY -> fj.s(R.string.e_https) to fj.s(R.string.e_https_t, host)
            E.ERROR_SECURITY_BAD_CERT, E.ERROR_SECURITY_SSL, E.ERROR_BAD_HSTS_CERT -> fj.s(R.string.e_cert) to fj.s(R.string.e_cert_t, host)
            E.ERROR_SAFEBROWSING_PHISHING_URI, E.ERROR_SAFEBROWSING_MALWARE_URI, E.ERROR_SAFEBROWSING_UNWANTED_URI, E.ERROR_SAFEBROWSING_HARMFUL_URI -> fj.s(R.string.e_danger) to fj.s(R.string.e_danger_t, host)
            else -> fj.s(R.string.e_other) to fj.s(R.string.e_other_t, host, e.code)
        }
        val button = when (e.category) {
            E.ERROR_CATEGORY_SAFEBROWSING -> ""
            else -> if (e.code == E.ERROR_HTTPS_ONLY) "<button onclick='document.reloadWithHttpsOnlyException()'>${fj.s(R.string.open_http)}</button>"
            else "<button onclick='location.reload()'>${fj.s(R.string.retry)}</button>"
        }
        val html = """<!doctype html><html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>$head</title><style>:root{color-scheme:light dark}body{margin:0;min-height:90vh;display:flex;flex-direction:column;justify-content:center;padding:0 28px;font:17px/1.5 sans-serif;background:light-dark(#edf4ff,#0e1b37);color:light-dark(#0f2350,#edf4ff)}
h1{font:700 30px/1.2 sans-serif;margin:0 0 12px}p{margin:0 0 28px;max-width:34em}button{align-self:flex-start;font:600 16px sans-serif;padding:14px 22px;border:0;border-radius:17px;background:linear-gradient(120deg,#7cf0d8,#6fb4ff);color:#0f3177}</style>
<h1>$head</h1><p>$body</p>$button</html>"""
        return "data:text/html;charset=utf-8;base64," + Base64.encodeToString(html.toByteArray(), Base64.NO_WRAP)
    }
}
