plugins {
    id("dev.kikugie.stonecutter")
    id("net.fabricmc.fabric-loom") version "1.20.2" apply false
    id("net.fabricmc.fabric-loom-remap") version "1.20.2" apply false
    id("net.neoforged.moddev") version "2.0.151" apply false
}

stonecutter active "26.4.1-fabric"

stonecutter parameters {
    val loader = current.project.substringAfterLast('-')
    constants.match(loader, "fabric", "neoforge")
    constants["unobfuscated"] = eval(current.version, ">=26.1")
}

stonecutter.tasks {
    order("buildAndCollect")
}

tasks.register("chiseledBuild") {
    group = "project"
    description = "Builds all 6 ShieldSlide targets and collects JARs into build/libs/"
    dependsOn(stonecutter.tasks.named("buildAndCollect"))
}
