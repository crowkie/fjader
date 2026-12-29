package se.fjader.android

/** Dialogs that a page, or the app itself, wants to show. Each one is answered exactly once. */
sealed class Ask(private val onDismiss: () -> Unit) {
    private var done = false
    fun once(block: () -> Unit) { if (!done) { done = true; block() } }
    fun dismiss() = once(onDismiss)

    class Confirm(
        val title: String, val text: String, val yes: String, val no: String?,
        val onYes: () -> Unit, val onNo: () -> Unit, dismiss: () -> Unit = onNo,
    ) : Ask(dismiss)

    class Input(val title: String, val text: String, val initial: String, val onOk: (String) -> Unit, dismiss: () -> Unit) : Ask(dismiss)

    class Login(val title: String, val text: String, val user: String, val onlyPassword: Boolean, val onOk: (String, String) -> Unit, dismiss: () -> Unit) : Ask(dismiss)

    data class Option(val id: String, val label: String, val selected: Boolean, val enabled: Boolean, val header: Boolean)
    class Choose(val title: String, val options: List<Option>, val multiple: Boolean, val onOk: (List<String>) -> Unit, dismiss: () -> Unit) : Ask(dismiss)

    class Date(val initial: String, val withDate: Boolean, val withTime: Boolean, val onOk: (String) -> Unit, dismiss: () -> Unit) : Ask(dismiss)
}
