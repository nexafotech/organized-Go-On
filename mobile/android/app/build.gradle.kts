import java.util.Base64
import java.util.Properties

plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

val qaSuffixEarly = System.getenv("GOON_QA_SUFFIX") ?: project.findProperty("qaSuffix")?.toString()
if (file("google-services.json").exists() && qaSuffixEarly.isNullOrBlank()) {
    apply(plugin = "com.google.gms.google-services")
}

android {
    namespace = "com.aifaceattendance.mobile_app"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion

    compileOptions {
        isCoreLibraryDesugaringEnabled = true
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    defaultConfig {
        // TODO: Specify your own unique Application ID (https://developer.android.com/studio/build/application-id.html).
        applicationId = "com.aifaceattendance.mobile_app"
        val qaSuffix = System.getenv("GOON_QA_SUFFIX") ?: project.findProperty("qaSuffix")?.toString()
        if (!qaSuffix.isNullOrBlank()) {
            applicationIdSuffix = qaSuffix
        }
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        // Uses the version code from pubspec.yaml. When using split APKs, 1000 * ABI_VERSION
        // is added automatically by Flutter. (https://developer.android.com/studio/build/configure-apk-splits#configure-APK-versions)
        // You can force using the value of versionCode by specifying the `-P force-version-code-ignoring-abi=true`
        // flag during build.
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    signingConfigs {
        val keyPropsFile = rootProject.file("key.properties")
        val hasKeyProps = keyPropsFile.exists()
        val envStorePath = System.getenv("GOON_KEYSTORE_PATH")
        if (hasKeyProps || !envStorePath.isNullOrBlank()) {
            create("release") {
                if (hasKeyProps) {
                    val props = Properties()
                    keyPropsFile.inputStream().use { props.load(it) }
                    storeFile = file(props.getProperty("storeFile"))
                    storePassword = props.getProperty("storePassword")
                    keyAlias = props.getProperty("keyAlias")
                    keyPassword = props.getProperty("keyPassword")
                } else {
                    storeFile = file(envStorePath!!)
                    storePassword = System.getenv("GOON_KEYSTORE_PASSWORD") ?: ""
                    keyAlias = System.getenv("GOON_KEY_ALIAS") ?: ""
                    keyPassword = System.getenv("GOON_KEY_PASSWORD") ?: ""
                }
            }
        }
    }

    buildTypes {
        release {
            val releaseSigning = signingConfigs.findByName("release")
            if (releaseSigning != null) {
                signingConfig = releaseSigning
            } else if (System.getenv("GOON_REQUIRE_RELEASE_SIGNING") == "true") {
                throw GradleException("Release signing config missing: provide mobile/android/key.properties or GOON_KEYSTORE_* env vars.")
            } else {
                // Fallback for local non-release CI checks only; owner must supply key.properties for store builds.
                signingConfig = signingConfigs.getByName("debug")
            }
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

flutter {
    source = "../.."
}

dependencies {
    coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.4")
}

gradle.taskGraph.whenReady {
    val runningReleaseBuild = allTasks.any {
        it.project == project &&
            it.name.contains("Release", ignoreCase = true) &&
            !it.name.contains("UnitTest", ignoreCase = true) &&
            !it.name.contains("Lint", ignoreCase = true)
    }
    if (runningReleaseBuild && System.getenv("GOON_ALLOW_UNPINNED_RELEASE") != "true") {
        val decodedDefines = mutableMapOf<String, String>()
        val rawDefines = project.findProperty("dart-defines")?.toString() ?: ""
        if (rawDefines.isNotBlank()) {
            for (item in rawDefines.split(",")) {
                val trimmed = item.trim()
                if (trimmed.isNotEmpty()) {
                    val decoded = String(Base64.getDecoder().decode(trimmed), Charsets.UTF_8)
                    val eq = decoded.indexOf('=')
                    if (eq > 0) {
                        decodedDefines[decoded.substring(0, eq)] = decoded.substring(eq + 1)
                    }
                }
            }
        }
        val goonEnv = decodedDefines["GOON_ENV"] ?: "production"
        if (goonEnv == "production") {
            val rawPins = decodedDefines["GOON_SPKI_PINS"] ?: ""
            val validPins = rawPins
                .split(Regex("[\\s,;]+"))
                .map { it.trim() }
                .filter { it.isNotEmpty() }
                .filter { pin ->
                    val afterPrefix = pin.removePrefix("sha256/").removePrefix("SHA256/")
                    val norm = if (afterPrefix.startsWith("/") && afterPrefix.length == 45) {
                        afterPrefix.substring(1)
                    } else {
                        afterPrefix
                    }
                    val upper = norm.uppercase()
                    val hasPlaceholder = upper.contains("PLACEHOLDER") ||
                        upper.contains("REPLACE") ||
                        upper.contains("DUMMY") ||
                        upper.contains("CHANGEME") ||
                        upper.contains("TODO") ||
                        upper.contains("EXAMPLE")
                    val decodedBytes = try {
                        Base64.getDecoder().decode(norm)
                    } catch (_: Exception) {
                        ByteArray(0)
                    }
                    !hasPlaceholder && decodedBytes.size == 32
                }
                .toSet()
            if (validPins.size < 2) {
                throw GradleException(
                    "RELEASE BUILD BLOCKED: Production release builds require at least 2 valid non-placeholder SHA-256 SPKI pins (primary + backup) via --dart-define=GOON_SPKI_PINS=sha256/<primary>,sha256/<backup>. See docs/CERT_PINNING.md."
                )
            }
        }
    }
}
