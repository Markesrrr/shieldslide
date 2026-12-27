pluginManagement {
    repositories {
        mavenLocal()
        mavenCentral()
        gradlePluginPortal()
        maven("https://maven.fabricmc.net/") { name = "Fabric" }
        maven("https://maven.neoforged.net/releases/") { name = "NeoForged" }
        maven("https://maven.kikugie.dev/releases") { name = "KikuGie Releases" }
    }
}

plugins {
    id("org.gradle.toolchains.foojay-resolver-convention") version "1.0.0"
    id("dev.kikugie.stonecutter") version "0.10.1"
}

rootProject.name = "shieldslide"

stonecutter {
    create(rootProject) {
        fun target(mcVersion: String, loader: String, script: String) {
            version("$mcVersion-$loader", mcVersion).buildscript(script)
        }

        target("1.21.1", "fabric", "build.fabric-remap.gradle.kts")
        target("1.21.1", "neoforge", "build.neoforge.gradle.kts")
        target("26.1.2", "fabric", "build.fabric.gradle.kts")
        target("26.1.2", "neoforge", "build.neoforge.gradle.kts")
        target("26.4.1", "fabric", "build.fabric.gradle.kts")
        target("26.4.1", "neoforge", "build.neoforge.gradle.kts")

        vcsVersion = "26.4.1-fabric"
    }
}
