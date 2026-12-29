package se.fjader.android

import android.Manifest
import org.mozilla.geckoview.AllowOrDeny
import org.mozilla.geckoview.GeckoResult
import org.mozilla.geckoview.GeckoSession
import org.mozilla.geckoview.GeckoSession.PermissionDelegate
import org.mozilla.geckoview.GeckoSession.PromptDelegate
import org.mozilla.geckoview.GeckoSession.PromptDelegate.PromptResponse

private typealias Answer = GeckoResult<PromptResponse>

class PagePrompts(private val fj: Fjader) : PromptDelegate {
    private fun yesNo(title: String, text: String, yes: String, no: String, p: PromptDelegate.BasePrompt, answer: (Boolean) -> PromptResponse): Answer {
        val r = Answer()
        fj.ask(Ask.Confirm(title, text, yes, no, { r.complete(answer(true)) }, { r.complete(answer(false)) }, { r.complete(p.dismiss()) }))
        return r
    }
    private fun of(v: Boolean) = if (v) AllowOrDeny.ALLOW else AllowOrDeny.DENY

    override fun onAlertPrompt(s: GeckoSession, p: PromptDelegate.AlertPrompt): Answer {
        val r = Answer(); val done = { r.complete(p.dismiss()) }
        fj.ask(Ask.Confirm(p.title.orEmpty(), p.message.orEmpty(), fj.s(R.string.ok), null, done, done)); return r
    }
    override fun onButtonPrompt(s: GeckoSession, p: PromptDelegate.ButtonPrompt): Answer =
        yesNo(p.title.orEmpty(), p.message.orEmpty(), fj.s(R.string.ok), fj.s(R.string.cancel), p) { p.confirm(if (it) PromptDelegate.ButtonPrompt.Type.POSITIVE else PromptDelegate.ButtonPrompt.Type.NEGATIVE) }
    override fun onBeforeUnloadPrompt(s: GeckoSession, p: PromptDelegate.BeforeUnloadPrompt): Answer =
        yesNo(fj.s(R.string.leave_title), fj.s(R.string.leave_text), fj.s(R.string.leave), fj.s(R.string.stay), p) { p.confirm(of(it)) }
    override fun onRepostConfirmPrompt(s: GeckoSession, p: PromptDelegate.RepostConfirmPrompt): Answer =
        yesNo(fj.s(R.string.resend_title), fj.s(R.string.resend_text), fj.s(R.string.resend), fj.s(R.string.cancel), p) { p.confirm(of(it)) }
    override fun onPopupPrompt(s: GeckoSession, p: PromptDelegate.PopupPrompt): Answer =
        yesNo(fj.s(R.string.popup_title), Web.host(p.targetUri), fj.s(R.string.open), fj.s(R.string.block), p) { p.confirm(of(it)) }

    override fun onTextPrompt(s: GeckoSession, p: PromptDelegate.TextPrompt): Answer {
        val r = Answer()
        fj.ask(Ask.Input(p.title.orEmpty(), p.message.orEmpty(), p.defaultValue.orEmpty(), { r.complete(p.confirm(it)) }, { r.complete(p.dismiss()) })); return r
    }
    override fun onAuthPrompt(s: GeckoSession, p: PromptDelegate.AuthPrompt): Answer {
        val r = Answer(); val only = p.authOptions.flags and PromptDelegate.AuthPrompt.AuthOptions.Flags.ONLY_PASSWORD != 0
        fj.ask(Ask.Login(fj.s(R.string.sign_in_to, Web.host(p.authOptions.uri)), p.message.orEmpty(), p.authOptions.username.orEmpty(), only,
            { u, w -> r.complete(if (only) p.confirm(w) else p.confirm(u, w)) }, { r.complete(p.dismiss()) })); return r
    }
    override fun onChoicePrompt(s: GeckoSession, p: PromptDelegate.ChoicePrompt): Answer {
        val r = Answer(); val list = mutableListOf<Ask.Option>()
        fun add(cs: Array<out PromptDelegate.ChoicePrompt.Choice>, on: Boolean) {
            for (c in cs) {
                if (c.separator) continue
                val kids = c.items
                list += Ask.Option(c.id, c.label, c.selected, on && !c.disabled, kids != null)
                if (kids != null) add(kids, on && !c.disabled)
            }
        }
        add(p.choices, true)
        val multi = p.type == PromptDelegate.ChoicePrompt.Type.MULTIPLE
        fj.ask(Ask.Choose(p.title ?: p.message.orEmpty(), list, multi,
            { ids -> r.complete(if (multi) p.confirm(ids.toTypedArray()) else p.confirm(ids.first())) }, { r.complete(p.dismiss()) }))
        return r
    }
    override fun onDateTimePrompt(s: GeckoSession, p: PromptDelegate.DateTimePrompt): Answer {
        val t = PromptDelegate.DateTimePrompt.Type.DATE; val r = Answer()
        val ok = { v: String -> r.complete(p.confirm(v)); Unit }; val no = { r.complete(p.dismiss()) }
        fj.ask(when (p.type) {
            t -> Ask.Date(p.defaultValue.orEmpty(), true, false, ok, no)
            PromptDelegate.DateTimePrompt.Type.TIME -> Ask.Date(p.defaultValue.orEmpty(), false, true, ok, no)
            PromptDelegate.DateTimePrompt.Type.DATETIME_LOCAL -> Ask.Date(p.defaultValue.orEmpty(), true, true, ok, no)
            PromptDelegate.DateTimePrompt.Type.MONTH -> Ask.Input(fj.s(R.string.pick_month), fj.s(R.string.month_hint), p.defaultValue.orEmpty(), ok, no)
            else -> Ask.Input(fj.s(R.string.pick_week), fj.s(R.string.week_hint), p.defaultValue.orEmpty(), ok, no)
        }); return r
    }
    override fun onColorPrompt(s: GeckoSession, p: PromptDelegate.ColorPrompt): Answer {
        val r = Answer()
        fj.ask(Ask.Input(fj.s(R.string.pick_color), fj.s(R.string.color_hint), p.defaultValue.orEmpty(), { r.complete(if (it.matches(Regex("#[0-9a-fA-F]{6}"))) p.confirm(it) else p.dismiss()) }, { r.complete(p.dismiss()) })); return r
    }
    override fun onFilePrompt(s: GeckoSession, p: PromptDelegate.FilePrompt): Answer {
        val r = Answer()
        fj.host?.pickFiles(p.mimeTypes ?: emptyArray(), p.type == PromptDelegate.FilePrompt.Type.MULTIPLE) { uris ->
            r.complete(if (uris.isEmpty()) p.dismiss() else fj.host?.let { p.confirm(it, uris.toTypedArray()) } ?: p.dismiss())
        } ?: r.complete(p.dismiss())
        return r
    }
}

class PagePermissions(private val fj: Fjader) : PermissionDelegate {
    override fun onAndroidPermissionsRequest(s: GeckoSession, p: Array<String>?, cb: PermissionDelegate.Callback) {
        fj.host?.permissions(p.orEmpty()) { if (it) cb.grant() else cb.reject() } ?: cb.reject()
    }

    override fun onContentPermissionRequest(s: GeckoSession, p: PermissionDelegate.ContentPermission): GeckoResult<Int> {
        val site = Web.host(p.uri)
        val text = when (p.permission) {
            PermissionDelegate.PERMISSION_AUTOPLAY_INAUDIBLE -> return GeckoResult.fromValue(PermissionDelegate.ContentPermission.VALUE_ALLOW)
            PermissionDelegate.PERMISSION_GEOLOCATION -> fj.s(R.string.may_location, site)
            PermissionDelegate.PERMISSION_PERSISTENT_STORAGE -> fj.s(R.string.may_storage, site)
            PermissionDelegate.PERMISSION_MEDIA_KEY_SYSTEM_ACCESS -> fj.s(R.string.may_drm, site)
            PermissionDelegate.PERMISSION_STORAGE_ACCESS -> fj.s(R.string.may_cookies, Web.host(p.thirdPartyOrigin))
            PermissionDelegate.PERMISSION_LOCAL_DEVICE_ACCESS, PermissionDelegate.PERMISSION_LOCAL_NETWORK_ACCESS -> fj.s(R.string.may_network, site)
            else -> return GeckoResult.fromValue(PermissionDelegate.ContentPermission.VALUE_DENY)
        }
        val r = GeckoResult<Int>()
        fj.ask(Ask.Confirm(text, "", fj.s(R.string.allow), fj.s(R.string.deny),
            { r.complete(PermissionDelegate.ContentPermission.VALUE_ALLOW) }, { r.complete(PermissionDelegate.ContentPermission.VALUE_DENY) },
            { r.complete(PermissionDelegate.ContentPermission.VALUE_PROMPT) }))
        return r
    }

    override fun onMediaPermissionRequest(s: GeckoSession, uri: String, video: Array<PermissionDelegate.MediaSource>?, audio: Array<PermissionDelegate.MediaSource>?, cb: PermissionDelegate.MediaCallback) {
        val v = video?.firstOrNull(); val a = audio?.firstOrNull()
        if (v == null && a == null) return cb.reject()
        val text = if (v != null && a != null) R.string.may_both else if (v != null) R.string.may_camera else R.string.may_mic
        fj.ask(Ask.Confirm(fj.s(text, Web.host(uri)), "", fj.s(R.string.allow), fj.s(R.string.deny), {
            val need = listOfNotNull(v?.let { Manifest.permission.CAMERA }, a?.let { Manifest.permission.RECORD_AUDIO }).toTypedArray()
            fj.host?.permissions(need) { if (it) cb.grant(v, a) else cb.reject() } ?: cb.reject()
        }, { cb.reject() }))
    }
}
