plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.rawr.doom"
    compileSdk = 36
    ndkVersion = "29.0.14206865"

    defaultConfig {
        applicationId = "com.rawr.doom"
        minSdk = 29
        targetSdk = 36
        versionCode = 1000
        versionName = "1.0"
        manifestPlaceholders["label"] = "Rawr Doom"
        // The phone build is arm64 only; the automatic check on GitHub's emulator adds -Pemulator.
        ndk { abiFilters += if (project.hasProperty("emulator")) listOf("x86_64") else listOf("arm64-v8a") }
        externalNativeBuild { cmake { arguments += "-DCMAKE_BUILD_TYPE=Release" } }
    }
    // The same test key every time, so a new test build installs over the last one. Not a release key.
    signingConfigs.getByName("debug") {
        storeFile = file("test.keystore")
        storePassword = "android"
        keyAlias = "androiddebugkey"
        keyPassword = "android"
    }
    buildTypes {
        // Test builds are an app of their own beside the released one.
        debug {
            isDebuggable = project.hasProperty("emulator")           // the automatic check has two test keys, see GameView.key
            applicationIdSuffix = ".test"
            versionNameSuffix = "-test"
            manifestPlaceholders["label"] = "Rawr Doom test"
        }
        // Comes out unsigned: the release key is not on GitHub, see RELEASING.md.
        release { isMinifyEnabled = false }
    }
    externalNativeBuild { cmake { path = file("src/main/cpp/CMakeLists.txt"); version = "3.31.6" } }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    androidResources { noCompress += listOf("wav", "ogg") }
    lint { abortOnError = false }
}
kotlin { compilerOptions { jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17) } }
