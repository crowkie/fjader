package se.fjader.android

import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts

/** What a page can need from Android: files and permissions. The window on screen answers. */
abstract class HostActivity : ComponentActivity() {
    protected lateinit var fj: Fjader
    var page: AppWindow? = null
    private var onFiles: ((List<Uri>) -> Unit)? = null
    private var onGrant: ((Boolean) -> Unit)? = null

    private val one = registerForActivityResult(ActivityResultContracts.OpenDocument()) { files(listOfNotNull(it)) }
    private val many = registerForActivityResult(ActivityResultContracts.OpenMultipleDocuments()) { files(it) }
    private val grant = registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { r ->
        // An approximate location is enough.
        val location = r.keys.any { "LOCATION" in it }
        val cb = onGrant; onGrant = null
        cb?.invoke(if (location) r.values.any { it } else r.values.all { it })
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        fj = Fjader.get(this)
        fj.host = this
        enableEdgeToEdge()
        getWindow().isNavigationBarContrastEnforced = false
    }

    override fun onResume() { super.onResume(); fj.host = this }
    override fun onStop() { super.onStop(); fj.popup = null }
    override fun onDestroy() { if (fj.host === this) fj.host = null; super.onDestroy() }

    private fun files(l: List<Uri>) { val cb = onFiles; onFiles = null; cb?.invoke(l) }

    fun pickFiles(types: Array<String>, multiple: Boolean, done: (List<Uri>) -> Unit) {
        files(emptyList())
        onFiles = done
        val t = types.mapNotNull { x -> if ('/' in x) x else android.webkit.MimeTypeMap.getSingleton().getMimeTypeFromExtension(x.removePrefix(".")) }
            .ifEmpty { listOf("*/*") }.toTypedArray()
        if (multiple) many.launch(t) else one.launch(t)
    }

    fun permissions(p: Array<out String>, done: (Boolean) -> Unit) {
        onGrant?.invoke(false)
        onGrant = done
        grant.launch(arrayOf(*p))
    }

}

