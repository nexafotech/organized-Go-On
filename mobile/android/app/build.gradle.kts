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
