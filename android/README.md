# DataForge Android

Native Android client for DataForge, built with Kotlin and Jetpack Compose.

## Architecture

Android app -> HTTPS FastAPI API -> the existing PostgreSQL database.

The Android app never connects directly to PostgreSQL and does not duplicate backend business logic.

## Configuration

- Application ID: `com.dataforge.android`
- Minimum Android: API 26
- UI: Jetpack Compose + Material 3
- Networking: Retrofit + OkHttp
- API base URL: Railway backend, configured in `app/build.gradle.kts`

## Mobile sign-in

1. Android creates a random PKCE verifier and OAuth state.
2. It opens `/api/v1/auth/mobile/google/login` in the system browser.
3. The backend uses the existing Google OAuth client and callback, then redirects a short-lived, single-use authorization code to `dataforge://auth/callback`.
4. Android checks the returned state and exchanges the code plus PKCE verifier.
5. The backend returns a 15-minute access token and a rotating 30-day refresh token.
6. The app encrypts tokens and pending PKCE state with an AES-GCM key held by Android Keystore.
7. API requests use bearer access tokens. OkHttp rotates the refresh token after an expired access token response. Sign-out revokes the mobile session.

The custom URI scheme is protected against intercepted-code use by PKCE. Before publishing, consider moving the callback to a verified HTTPS Android App Link and publish the matching Digital Asset Links file with the release signing certificate fingerprint.

## Backend configuration

Set `MOBILE_TOKEN_SECRET` to a separate cryptographically random secret of at least 32 characters. Do not reuse `SESSION_SECRET_KEY`. Set `MOBILE_REDIRECT_URI=dataforge://auth/callback` unless the Android callback scheme is intentionally changed. Google OAuth continues using the existing client ID, client secret, and callback URL.

The Alembic revision `7d3f8a9c1b20` adds mobile authorization-code and session tables. Apply it with `alembic upgrade head` only after validating the migration in a test database. It has not been applied to the production Railway database.

## Current app coverage

The Android workspace is being brought into visual and functional parity with the website. The current parity branch aligns the light workspace theme, keeps the five primary destinations in bottom navigation, reserves the dark drawer for secondary management/reference/system pages, displays pipeline stage status in a dedicated dialog, and provides dataset search/domain filters plus expanded metadata inspection. Existing API-backed screens cover dashboard, projects, requests, discovery, datasets, quality/lineage inspection, export creation/listing, and account. This is still an in-progress implementation: features without a corresponding backend endpoint are not simulated, and it must not be treated as feature-complete until all pages and actions are verified against the live API and on a physical Android device.

## Build and verification

Open the `android` directory in Android Studio, allow Gradle sync, then build and run on an emulator or device. The Android project has not yet been compiled or tested on a local Android SDK; do not treat an APK as release-ready until that verification is complete.
