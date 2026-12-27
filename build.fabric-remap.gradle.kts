plugins {
    java
    id("net.fabricmc.fabric-loom-remap")
}

val modId = property("mod.id").toString()
val modVersion = property("mod.version").toString()
val modGroup = property("mod.group").toString()
val mcVersion = stonecutter.current.version
val javaVer = property("java.version").toString().toInt()

group = modGroup
version = "$modVersion+${project.name}"

base {
    archivesName.set(modId)
}

repositories {
    mavenCentral()
}

dependencies {
    minecraft("com.mojang:minecraft:$mcVersion")
    mappings(loom.officialMojangMappings())
    modImplementation("net.fabricmc:fabric-loader:${property("deps.fabric_loader")}")
    modImplementation("net.fabricmc.fabric-api:fabric-api:${property("deps.fabric_api")}")

    testImplementation(platform("org.junit:junit-bom:${property("deps.junit")}"))
    testImplementation("org.junit.jupiter:junit-jupiter")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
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
    exclude("META-INF/neoforge.mods.toml")
    val props = mapOf(
        "mod_id" to modId,
        "mod_name" to project.property("mod.name").toString(),
        "mod_version" to modVersion,
        "mod_description" to project.property("mod.description").toString(),
        "mod_license" to project.property("mod.license").toString(),
        "mod_authors" to project.property("mod.authors").toString(),
        "fabric_loader" to project.property("deps.fabric_loader").toString(),
        "fabric_loader_min" to project.property("deps.fabric_loader_min").toString(),
        "mc_dep" to project.property("mc.dep").toString(),
        "java_version" to javaVer.toString(),
        "pack_format" to project.property("pack.format").toString(),
        "pack_extra" to ""
    )
    inputs.properties(props)
    filesMatching(listOf("fabric.mod.json", "pack.mcmeta")) {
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
    dependsOn(tasks.named("remapJar"))
    from(tasks.named("remapJar"))
    into(rootProject.layout.buildDirectory.dir("libs"))
}
