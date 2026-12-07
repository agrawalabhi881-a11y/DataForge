# DataForge Android

Native Android client for DataForge, built with Kotlin and Jetpack Compose.

## Architecture

Android app -> HTTPS FastAPI API -> existing Railway PostgreSQL database.

The Android app never connects directly to PostgreSQL and does not duplicate backend business logic.

## Configuration

- Application ID: com.dataforge.android
- Minimum Android: API 26
- UI: Jetpack Compose + Material 3
- Networking: Retrofit + OkHttp
- API base URL: production Railway backend, configured in app/build.gradle.kts

## Backend authentication dependency

The current FastAPI backend authenticates requests through a Starlette browser session cookie. A secure mobile OAuth handoff is not yet implemented. Android must not embed the Google client secret or try to reuse Chrome's private cookie store.

The next backend change must implement a short-lived, single-use OAuth authorization code returned to a verified Android App Link, exchanged by the app for revocable mobile access and refresh tokens. Store tokens using Android Keystore-backed encryption. Until then, the app deliberately displays the sign-in requirement instead of fabricating an authenticated user.

## Current implementation

The repository contains Android Gradle configuration, the app manifest, API response/request models, Retrofit API mappings for the existing FastAPI routes, a repository layer, and Compose workspace screens for dashboard, projects, dataset requests, discovery, datasets, quality/lineage display, export creation, and account.

## Build and verification

Open the android directory in Android Studio, allow Gradle sync, then build the app. This initial scaffold has not yet been built on a local Android SDK. Fix any dependency or compiler issues found during the first Gradle sync before extending features.
