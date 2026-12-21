package com.seohokang.kangdalcom

import android.app.Activity
import android.app.WallpaperManager
import android.content.ContentValues
import android.content.Intent
import android.graphics.BitmapFactory
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.MediaStore
import android.util.Base64
import android.view.View
import android.webkit.JavascriptInterface
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import android.widget.Toast
import org.json.JSONObject
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/**
 * 강달콤 (KANG DALCOM WALLPAPER) — made by SeohoKang · NO ADS
 *
 * A single-screen WebView shell around the offline, self-contained wallpaper studio.
 * The page paints 12 original wallpapers (Canvas 2D) + user photos, then hands a
 * high-resolution bitmap to [WallpaperBridge] which calls Android's WallpaperManager
 * to apply it to the home screen, the lock screen, or both in one tap.
 */
class MainActivity : Activity() {

    private lateinit var webView: WebView
    private var filePathCallback: ValueCallback<Array<Uri>>? = null

    companion object {
        private const val FILE_CHOOSER_REQUEST = 4242
        private const val BG = "#050B13"
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val root = FrameLayout(this)
        root.setBackgroundColor(Color.parseColor(BG))

        webView = WebView(this).apply {
            setBackgroundColor(Color.parseColor(BG))
            overScrollMode = View.OVER_SCROLL_NEVER
        }
        root.addView(webView, FrameLayout.LayoutParams(
            FrameLayout.LayoutParams.MATCH_PARENT,
            FrameLayout.LayoutParams.MATCH_PARENT
        ))
        setContentView(root)

        val ws = webView.settings
        ws.javaScriptEnabled = true
        ws.domStorageEnabled = true
        ws.allowFileAccess = true
        ws.allowContentAccess = true
        ws.mediaPlaybackRequiresUserGesture = false
        ws.setSupportZoom(false)
        ws.builtInZoomControls = false
        ws.textZoom = 100
        ws.cacheMode = WebSettings.LOAD_DEFAULT

        webView.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean {
                val url = request?.url?.toString() ?: return false
                // The app is fully offline: only local assets may load.
                return !url.startsWith("file:///android_asset/")
            }
        }

        webView.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(
                webView: WebView?,
                filePathCallback: ValueCallback<Array<Uri>>?,
                fileChooserParams: FileChooserParams?
            ): Boolean {
                this@MainActivity.filePathCallback?.onReceiveValue(null)
                this@MainActivity.filePathCallback = filePathCallback
                val pick = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                    addCategory(Intent.CATEGORY_OPENABLE)
                    type = "image/*"
                    putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("image/*"))
                    addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                }
                return try {
                    @Suppress("DEPRECATION")
                    startActivityForResult(Intent.createChooser(pick, "배경화면으로 만들 사진 선택"), FILE_CHOOSER_REQUEST)
                    true
                } catch (t: Throwable) {
                    this@MainActivity.filePathCallback = null
                    toast("갤러리를 열 수 없어요: ${t.message ?: t.javaClass.simpleName}")
                    false
                }
            }
        }

        webView.addJavascriptInterface(WallpaperBridge(), "AndroidWallpaper")
        webView.loadUrl("file:///android_asset/index.html")
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != FILE_CHOOSER_REQUEST) return
        val cb = filePathCallback
        filePathCallback = null
        if (cb == null) return
        if (resultCode == RESULT_OK && data?.data != null) {
            val uri = data.data!!
            try {
                contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION)
            } catch (_: Throwable) {
                // not required for a one-time read
            }
            cb.onReceiveValue(arrayOf(uri))
        } else {
            cb.onReceiveValue(null)
        }
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (::webView.isInitialized && webView.canGoBack()) webView.goBack() else super.onBackPressed()
    }

    private fun toast(message: String) {
        Handler(Looper.getMainLooper()).post {
            Toast.makeText(applicationContext, message, Toast.LENGTH_SHORT).show()
        }
    }

    /** Native bridge exposed to the page as `window.AndroidWallpaper`. */
    inner class WallpaperBridge {

        private fun err(message: String): String =
            JSONObject().put("ok", false).put("error", message).toString()

        @JavascriptInterface
        fun isNative(): Boolean = true

        @JavascriptInterface
        fun getDeviceName(): String = Build.MANUFACTURER + " " + Build.MODEL

        /**
         * Apply a base64 JPEG data URL as the device wallpaper.
         * target: "home" (FLAG_SYSTEM) | "lock" (FLAG_LOCK) | "both".
         */
        @JavascriptInterface
        fun setWallpaper(dataUrl: String, target: String): String {
            return try {
                val b64 = dataUrl.substringAfter("base64,", dataUrl)
                val bytes = Base64.decode(b64, Base64.DEFAULT)
                val bmp = BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
                    ?: return err("이미지를 해석하지 못했어요")

                val flags: Int = when (target) {
                    "lock" -> WallpaperManager.FLAG_LOCK
                    "both" -> WallpaperManager.FLAG_SYSTEM or WallpaperManager.FLAG_LOCK
                    else -> WallpaperManager.FLAG_SYSTEM
                }
                val wm = WallpaperManager.getInstance(applicationContext)
                val latch = CountDownLatch(1)
                var result = "err:알 수 없는 오류"

                Handler(Looper.getMainLooper()).post {
                    try {
                        @Suppress("DEPRECATION")
                        wm.setBitmap(bmp, null, true, flags)
                        result = "ok"
                    } catch (t: Throwable) {
                        result = "err:" + (t.message ?: t.javaClass.simpleName)
                    } finally {
                        latch.countDown()
                    }
                }

                if (!latch.await(12, TimeUnit.SECONDS)) {
                    return err("적용 시간이 초과됐어요. 잠시 후 다시 시도해 주세요.")
                }
                if (result == "ok") {
                    JSONObject().put("ok", true).toString()
                } else {
                    err(result.removePrefix("err:"))
                }
            } catch (t: Throwable) {
                err(t.message ?: t.javaClass.simpleName)
            }
        }

        /** Save the rendered wallpaper to Pictures/강달콤 (no storage permission needed on Android 10+). */
        @JavascriptInterface
        fun saveImage(dataUrl: String, name: String): String {
            return try {
                val b64 = dataUrl.substringAfter("base64,", dataUrl)
                val bytes = Base64.decode(b64, Base64.DEFAULT)
                val resolver = applicationContext.contentResolver
                val values = ContentValues().apply {
                    put(MediaStore.Images.Media.DISPLAY_NAME, name)
                    put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
                    put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/강달콤")
                    put(MediaStore.Images.Media.IS_PENDING, 1)
                }
                val uri = resolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
                    ?: return err("갤러리에 저장할 위치를 만들지 못했어요")
                resolver.openOutputStream(uri)?.use { it.write(bytes) } ?: return err("파일을 쓸 수 없어요")
                values.clear()
                values.put(MediaStore.Images.Media.IS_PENDING, 0)
                resolver.update(uri, values, null, null)
                JSONObject().put("ok", true).toString()
            } catch (t: Throwable) {
                err(t.message ?: t.javaClass.simpleName)
            }
        }

        @JavascriptInterface
        fun toast(message: String) {
            this@MainActivity.toast(message)
        }
    }
}
