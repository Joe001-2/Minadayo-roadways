import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_dotenv/flutter_dotenv.dart';
import 'package:minadayo_roadways/screens/home_screen.dart';
import 'package:minadayo_roadways/services/telegram_web_app.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await dotenv.load(fileName: '.env');
  TelegramWebApp().init();
  runApp(const ProviderScope(child: MinadayoApp()));
}

class MinadayoApp extends StatelessWidget {
  const MinadayoApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Minadayo Roadways',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF667eea),
          primary: const Color(0xFF667eea),
          secondary: const Color(0xFF764ba2),
        ),
        useMaterial3: true,
        scaffoldBackgroundColor: const Color(0xFFf0f2f5),
      ),
      home: const HomeScreen(),
    );
  }
}
