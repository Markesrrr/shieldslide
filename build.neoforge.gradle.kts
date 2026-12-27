plugins {
    java
    id("net.neoforged.moddev")
}

val modId = property("mod.id").toString()
val modVersion = property("mod.version").toString()
val modGroup = property("mod.group").toString()
val javaVer = property("java.version").toString().toInt()
val isUnobf = stonecutter.eval(stonecutter.current.version, ">=26.1")

group = modGroup
version = "$modVersion+${project.name}"

base {
    archivesName.set(modId)
}

repositories {
    mavenCentral()
}

dependencies {
    testImplementation(platform("org.junit:junit-bom:${property("deps.junit")}"))
    testImplementation("org.junit.jupiter:junit-jupiter")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
}

neoForge {
    version = property("deps.neoforge").toString()

    runs {
        create("client") {
            client()
        }
        create("server") {
            server()
            programArgument("--nogui")
        }
    }

    mods {
        create(modId) {
            sourceSet(sourceSets.main.get())
        }
    }
}

java {
    toolchain {
        languageVersion.set(JavaLanguageVersion.of(javaVer))
    }
    withSourcesJar()
}

tasks.withType<JavaCompile>().configureEach {
    options.encoding = "UTF-8"
    options.release.set(javaVer)
}

tasks.test {
    useJUnitPlatform()
}

tasks.processResources {
    exclude("fabric.mod.json")
    val props = mapOf(
        "mod_id" to modId,
        "mod_name" to project.property("mod.name").toString(),
        "mod_version" to modVersion,
        "mod_description" to project.property("mod.description").toString(),
        "mod_license" to project.property("mod.license").toString(),
        "mod_authors" to project.property("mod.authors").toString(),
        "mc_range" to project.property("mc.range").toString(),
        "neoforge_range" to project.property("neoforge.range").toString(),
        "logo_key" to if (stonecutter.eval(stonecutter.current.version, ">=26.4")) "iconFile" else "logoFile",
        "pack_format" to project.property("pack.format").toString(),
        "pack_extra" to if (isUnobf) ",\n    \"min_format\": ${project.property("pack.format")},\n    \"max_format\": 999" else ""
    )
    inputs.properties(props)
    filesMatching(listOf("META-INF/neoforge.mods.toml", "pack.mcmeta")) {
        expand(props)
    }
}

tasks.jar {
    from(rootProject.file("LICENSE")) {
        rename { "${it}_$modId" }
    }
}

tasks.register<Copy>("buildAndCollect") {
    group = "build"
    dependsOn(tasks.jar)
    from(tasks.jar)
    into(rootProject.layout.buildDirectory.dir("libs"))
}
