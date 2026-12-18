#!/bin/bash
set -euo pipefail
mkdir -p lib
cat > pubspec.yaml <<'P'
name: gym
description: Gym members book classes and get reminders.
environment:
  sdk: ^3.0.0
dependencies:
  flutter:
    sdk: flutter
  supabase_flutter: any
  firebase_core: any
  firebase_messaging: any
P
cat > firebase.json <<'J'
{"flutter":{"platforms":{"android":{"default":{"projectId":"gym-app","appId":"1:1:android:1","fileOutput":"android/app/google-services.json"}}}}}
J
cat > lib/main.dart <<'D'
import 'package:flutter/material.dart';
void main() => runApp(const MaterialApp(home: Scaffold()));
D
git init -q && git add -A && git -c user.email=e@example.com -c user.name=eval commit -q -m init
