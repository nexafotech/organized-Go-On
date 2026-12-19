package com.aifaceattendance.mobile_app

import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.drawable.ColorDrawable
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.provider.MediaStore
import android.provider.Settings
import androidx.core.content.FileProvider
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.io.FileOutputStream

class MainActivity : FlutterActivity() {
    companion object {
        private const val AUTOMATION_CHANNEL = "com.aifaceattendance.mobile_app/automation"
        private var automationChannel: MethodChannel? = null
        private var pendingAction: Map<String, Any?>? = null

        fun dispatchAutomation(map: Map<String, Any?>) {
            val ch = automationChannel
            if (ch != null) {
                ch.invokeMethod("onAction", map)
            } else {
                pendingAction = map
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleIntent(intent)
    }

    private fun handleIntent(intent: Intent?) {
        // Security (B4): never process test automation intent extras in non-debuggable release builds.
        val isDebuggable = (applicationInfo.flags and android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0
        if (!isDebuggable) return
        if (intent == null) return
        val action = intent.getStringExtra("GOON_ACTION") ?: return
        val map = mutableMapOf<String, Any?>("action" to action)
        intent.getStringExtra("GOON_USER")?.let { map["user"] = it }
        intent.getStringExtra("GOON_PASS")?.let { map["pass"] = it }
        intent.getStringExtra("GOON_ROLE")?.let { map["role"] = it }
        intent.getStringExtra("GOON_THEME")?.let { map["theme"] = it }
        intent.getStringExtra("GOON_ROUTE")?.let { map["route"] = it }
        intent.getStringExtra("GOON_URL")?.let { map["url"] = it }
        intent.getStringExtra("GOON_FEATURE")?.let { map["feature"] = it }
        val tab = intent.getIntExtra("GOON_TAB", -1)
        if (tab >= 0) map["tab"] = tab
        dispatchAutomation(map)
    }

    private val FILE_SAVER_CHANNEL = "com.aifaceattendance.mobile_app/file_saver"
    private val APP_UPDATE_CHANNEL = "com.aifaceattendance.mobile_app/app_update"

    override fun onCreate(savedInstanceState: Bundle?) {
        try {
            val prefs = getSharedPreferences("FlutterSharedPreferences", Context.MODE_PRIVATE)
            val savedTheme = prefs.getString("flutter.pref_theme_mode", null)
            if (savedTheme == "dark") {
                window.setBackgroundDrawable(ColorDrawable(Color.parseColor("#04050A")))
                window.statusBarColor = Color.parseColor("#04050A")
                window.navigationBarColor = Color.parseColor("#04050A")
            } else {
                window.setBackgroundDrawable(ColorDrawable(Color.parseColor("#FFFFFF")))
                window.statusBarColor = Color.parseColor("#FFFFFF")
                window.navigationBarColor = Color.parseColor("#FFFFFF")
            }
        } catch (_: Exception) {
            window.setBackgroundDrawable(ColorDrawable(Color.parseColor("#FFFFFF")))
        }

        // On Android 12+ (API 31+), dismiss the native splash screen immediately when Flutter draws
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            splashScreen.setOnExitAnimationListener { splashScreenView ->
                splashScreenView.remove()
            }
        }

        super.onCreate(savedInstanceState)
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        val autoCh = MethodChannel(flutterEngine.dartExecutor.binaryMessenger, AUTOMATION_CHANNEL)
        automationChannel = autoCh
        autoCh.setMethodCallHandler { call, result ->
            when (call.method) {
                "getPendingAction" -> {
                    val act = pendingAction
                    pendingAction = null
                    result.success(act)
                }
                "openNotificationSettings" -> {
                    try {
                        val intent = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                            Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).apply {
                                putExtra(Settings.EXTRA_APP_PACKAGE, packageName)
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }
                        } else {
                            Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                                data = Uri.parse("package:$packageName")
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }
                        }
                        startActivity(intent)
                        result.success(true)
                    } catch (e: Exception) {
                        result.error("SETTINGS_ERROR", e.localizedMessage ?: "Cannot open notification settings", null)
                    }
                }
                else -> result.notImplemented()
            }
        }
        handleIntent(intent)


        // Existing File Saver Channel
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, FILE_SAVER_CHANNEL).setMethodCallHandler { call, result ->
            when (call.method) {
                "saveToDownloads" -> {
                    val bytes = call.argument<ByteArray>("bytes")
                    val fileName = call.argument<String>("fileName")
                    val mimeType = call.argument<String>("mimeType") ?: "application/octet-stream"

                    if (bytes == null || fileName == null) {
                        result.error("INVALID_ARGS", "bytes and fileName are required", null)
                        return@setMethodCallHandler
                    }

                    try {
                        val saveResult = saveFileToPublicDownloads(bytes, fileName, mimeType)
                        result.success(saveResult)
                    } catch (e: Exception) {
                        result.error("SAVE_FAILED", e.localizedMessage ?: "Failed to save file to Downloads", null)
                    }
                }
                "openFile" -> {
                    val uriString = call.argument<String>("uri")
                    val filePath = call.argument<String>("filePath")
                    val mimeType = call.argument<String>("mimeType") ?: "*/*"

                    try {
                        val opened = openDownloadedFile(uriString, filePath, mimeType)
                        result.success(opened)
                    } catch (e: Exception) {
                        result.error("OPEN_FAILED", e.localizedMessage ?: "Failed to open file", null)
                    }
                }
                "openNotificationSettings" -> {
                    try {
                        val intent = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                            Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).apply {
                                putExtra(Settings.EXTRA_APP_PACKAGE, packageName)
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }
                        } else {
                            Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                                data = Uri.parse("package:$packageName")
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }
                        }
                        startActivity(intent)
                        result.success(true)
                    } catch (e: Exception) {
                        result.error("SETTINGS_ERROR", e.localizedMessage ?: "Cannot open notification settings", null)
                    }
                }
                else -> result.notImplemented()
            }
        }

        // App Update Channel for Native APK Installation
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, APP_UPDATE_CHANNEL).setMethodCallHandler { call, result ->
            when (call.method) {
                "getPackageInfo" -> {
                    try {
                        val pInfo = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                            packageManager.getPackageInfo(packageName, android.content.pm.PackageManager.PackageInfoFlags.of(0))
                        } else {
                            @Suppress("DEPRECATION")
                            packageManager.getPackageInfo(packageName, 0)
                        }
                        val vCode = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                            pInfo.longVersionCode
                        } else {
                            @Suppress("DEPRECATION")
                            pInfo.versionCode.toLong()
                        }
                        val vName = pInfo.versionName ?: ""
                        result.success(mapOf(
                            "packageName" to packageName,
                            "versionCode" to vCode,
                            "versionName" to vName
                        ))
                    } catch (e: Exception) {
                        result.error("PACKAGE_INFO_FAILED", e.localizedMessage, null)
                    }
                }
                "canRequestPackageInstalls" -> {
                    val canInstall = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                        packageManager.canRequestPackageInstalls()
                    } else {
                        true
                    }
                    result.success(canInstall)
                }
                "openInstallPermissionSettings" -> {
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                        try {
                            val intent = Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES).apply {
                                data = Uri.parse("package:$packageName")
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }
                            startActivity(intent)
                            result.success(true)
                        } catch (e: Exception) {
                            result.error("SETTINGS_ERROR", e.localizedMessage, null)
                        }
                    } else {
                        result.success(true)
                    }
                }
                "installApk" -> {
                    val filePath = call.argument<String>("filePath")
                    if (filePath.isNullOrEmpty()) {
                        result.error("INVALID_PATH", "filePath is required", null)
                        return@setMethodCallHandler
                    }

                    try {
                        val file = File(filePath)
                        if (!file.exists()) {
                            result.error("FILE_NOT_FOUND", "APK file does not exist at $filePath", null)
                            return@setMethodCallHandler
                        }

                        // Check unknown sources permission on Android 8+
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && !packageManager.canRequestPackageInstalls()) {
                            val intent = Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES).apply {
                                data = Uri.parse("package:$packageName")
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }
                            startActivity(intent)
                            result.error("PERMISSION_REQUIRED", "Please allow unknown app installation for Go-On and try again.", null)
                            return@setMethodCallHandler
                        }

                        val contentUri: Uri = FileProvider.getUriForFile(
                            applicationContext,
                            "$packageName.fileprovider",
                            file
                        )

                        val installIntent = Intent(Intent.ACTION_VIEW).apply {
                            setDataAndType(contentUri, "application/vnd.android.package-archive")
                            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                        }

                        startActivity(installIntent)
                        result.success(true)
                    } catch (e: Exception) {
                        result.error("INSTALL_FAILED", e.localizedMessage ?: "Failed to launch package installer", null)
                    }
                }
                "openNotificationSettings" -> {
                    try {
                        val intent = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                            Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).apply {
                                putExtra(Settings.EXTRA_APP_PACKAGE, packageName)
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }
                        } else {
                            Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                                data = Uri.parse("package:$packageName")
                                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            }
                        }
                        startActivity(intent)
                        result.success(true)
                    } catch (e: Exception) {
                        result.error("SETTINGS_ERROR", e.localizedMessage ?: "Cannot open notification settings", null)
                    }
                }
                else -> result.notImplemented()
            }
        }
    }

    private fun saveFileToPublicDownloads(bytes: ByteArray, fileName: String, mimeType: String): Map<String, Any?> {
        val resolver = applicationContext.contentResolver

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            val contentValues = ContentValues().apply {
                put(MediaStore.MediaColumns.DISPLAY_NAME, fileName)
                put(MediaStore.MediaColumns.MIME_TYPE, mimeType)
                put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS)
                put(MediaStore.MediaColumns.IS_PENDING, 1)
            }

            val uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, contentValues)
                ?: throw IllegalStateException("Could not create MediaStore entry for Downloads")

            resolver.openOutputStream(uri)?.use { os ->
                os.write(bytes)
                os.flush()
            } ?: throw IllegalStateException("Could not open output stream for $uri")

            contentValues.clear()
            contentValues.put(MediaStore.MediaColumns.IS_PENDING, 0)
            resolver.update(uri, contentValues, null, null)

            val finalDisplayName = try {
                resolver.query(uri, arrayOf(MediaStore.MediaColumns.DISPLAY_NAME), null, null, null)?.use { cursor ->
                    if (cursor.moveToFirst()) {
                        cursor.getString(0)
                    } else {
                        fileName
                    }
                } ?: fileName
            } catch (_: Exception) {
                fileName
            }

            return mapOf(
                "success" to true,
                "uri" to uri.toString(),
                "path" to "Downloads/$finalDisplayName",
                "fileName" to finalDisplayName
            )
        } else {
            val downloadsDir = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS)
            if (!downloadsDir.exists()) {
                downloadsDir.mkdirs()
            }
            val targetFile = File(downloadsDir, fileName)
            FileOutputStream(targetFile).use { fos ->
                fos.write(bytes)
                fos.flush()
            }

            android.media.MediaScannerConnection.scanFile(
                applicationContext,
                arrayOf(targetFile.absolutePath),
                arrayOf(mimeType),
                null
            )

            return mapOf(
                "success" to true,
                "path" to targetFile.absolutePath,
                "fileName" to fileName
            )
        }
    }

    private fun openDownloadedFile(uriString: String?, filePath: String?, mimeType: String): Boolean {
        val uri = when {
            !uriString.isNullOrEmpty() -> Uri.parse(uriString)
            !filePath.isNullOrEmpty() -> {
                val file = File(filePath)
                if (!file.exists()) return false
                Uri.fromFile(file)
            }
            else -> return false
        }

        val viewIntent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, mimeType)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }

        return try {
            val chooser = Intent.createChooser(viewIntent, "Open Attendance Report")
            chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            startActivity(chooser)
            true
        } catch (e: Exception) {
            false
        }
    }
}
