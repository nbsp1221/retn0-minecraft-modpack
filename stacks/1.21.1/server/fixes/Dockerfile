FROM gradle:9.2.1-jdk21 AS build
WORKDIR /workspace
COPY settings.gradle build.gradle ./
COPY src/ src/
RUN --mount=type=cache,target=/home/gradle/.gradle \
    gradle --no-daemon --max-workers=2 jar

FROM itzg/minecraft-server:2026.8.1-java21
COPY --from=build /workspace/build/libs/retn0-fixes-*.jar /mods/retn0-fixes.jar
