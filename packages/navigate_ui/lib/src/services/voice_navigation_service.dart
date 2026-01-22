import 'package:flutter_tts/flutter_tts.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'dart:async';

final voiceNavigationServiceProvider = Provider<VoiceNavigationService>((ref) {
  return VoiceNavigationService();
});

enum VoiceLanguage {
  english('en-IN', 'English'),
  hindi('hi-IN', 'हिंदी'),
  tamil('ta-IN', 'தமிழ்'),
  telugu('te-IN', 'తెలుగు'),
  bengali('bn-IN', 'বাংলা'),
  marathi('mr-IN', 'मराठी'),
  gujarati('gu-IN', 'ગુજરાતી'),
  kannada('kn-IN', 'ಕನ್ನಡ'),
  malayalam('ml-IN', 'മലയാളം'),
  punjabi('pa-IN', 'ਪੰਜਾਬੀ');

  final String code;
  final String displayName;
  const VoiceLanguage(this.code, this.displayName);
}

class VoiceNavigationService {
  final FlutterTts _tts = FlutterTts();
  VoiceLanguage _currentLanguage = VoiceLanguage.english;
  bool _isEnabled = true;
  double _speechRate = 0.5;
  double _volume = 1.0;
  
  VoiceNavigationService() {
    _initializeTts();
  }

  Future<void> _initializeTts() async {
    await _tts.setLanguage(_currentLanguage.code);
    await _tts.setSpeechRate(_speechRate);
    await _tts.setVolume(_volume);
    await _tts.setPitch(1.0);
    
    _tts.setCompletionHandler(() {
      print('Voice instruction completed');
    });
    
    _tts.setErrorHandler((msg) {
      print('TTS Error: $msg');
    });
  }

  Future<void> setLanguage(VoiceLanguage language) async {
    _currentLanguage = language;
    await _tts.setLanguage(language.code);
  }

  Future<void> setSpeechRate(double rate) async {
    _speechRate = rate.clamp(0.0, 1.0);
    await _tts.setSpeechRate(_speechRate);
  }

  Future<void> setVolume(double volume) async {
    _volume = volume.clamp(0.0, 1.0);
    await _tts.setVolume(_volume);
  }

  void enable() {
    _isEnabled = true;
  }

  void disable() {
    _isEnabled = false;
    stop();
  }

  Future<void> speak(String text) async {
    if (!_isEnabled) return;
    
    await _tts.speak(text);
  }

  Future<void> stop() async {
    await _tts.stop();
  }

  Future<void> announceInstruction(NavigationInstruction instruction) async {
    if (!_isEnabled) return;

    final announcement = _formatInstruction(instruction);
    await speak(announcement);
  }

  String _formatInstruction(NavigationInstruction instruction) {
    switch (_currentLanguage) {
      case VoiceLanguage.hindi:
        return _formatInstructionHindi(instruction);
      case VoiceLanguage.tamil:
        return _formatInstructionTamil(instruction);
      case VoiceLanguage.telugu:
        return _formatInstructionTelugu(instruction);
      default:
        return _formatInstructionEnglish(instruction);
    }
  }

  String _formatInstructionEnglish(NavigationInstruction instruction) {
    final distance = instruction.distance;
    final distanceText = distance < 1000
        ? '${distance.toInt()} meters'
        : '${(distance / 1000).toStringAsFixed(1)} kilometers';

    switch (instruction.type) {
      case InstructionType.start:
        return 'Starting navigation to ${instruction.destination}';
      
      case InstructionType.turnLeft:
        return 'In $distanceText, turn left';
      
      case InstructionType.turnRight:
        return 'In $distanceText, turn right';
      
      case InstructionType.goStraight:
        return 'Continue straight for $distanceText';
      
      case InstructionType.uTurn:
        return 'In $distanceText, make a U-turn';
      
      case InstructionType.roundabout:
        return 'In $distanceText, take exit ${instruction.exitNumber} at the roundabout';
      
      case InstructionType.arrived:
        return 'You have arrived at your destination';
      
      case InstructionType.speedWarning:
        return 'Reduce speed. Speed limit is ${instruction.speedLimit} kilometers per hour';
      
      case InstructionType.trafficAhead:
        return 'Traffic ahead. Estimated delay: ${instruction.delayMinutes} minutes';
      
      case InstructionType.routeRecalculation:
        return 'Recalculating route. New route is ${instruction.additionalDistance} kilometers longer';
      
      default:
        return 'Continue on current road';
    }
  }

  String _formatInstructionHindi(NavigationInstruction instruction) {
    final distance = instruction.distance;
    final distanceText = distance < 1000
        ? '${distance.toInt()} मीटर'
        : '${(distance / 1000).toStringAsFixed(1)} किलोमीटर';

    switch (instruction.type) {
      case InstructionType.start:
        return '${instruction.destination} के लिए नेविगेशन शुरू';
      
      case InstructionType.turnLeft:
        return '$distanceText में, बाएं मुड़ें';
      
      case InstructionType.turnRight:
        return '$distanceText में, दाएं मुड़ें';
      
      case InstructionType.goStraight:
        return '$distanceText तक सीधे जाएं';
      
      case InstructionType.uTurn:
        return '$distanceText में, यू-टर्न लें';
      
      case InstructionType.roundabout:
        return '$distanceText में, राउंडअबाउट पर ${instruction.exitNumber} निकास लें';
      
      case InstructionType.arrived:
        return 'आप अपने गंतव्य पर पहुंच गए हैं';
      
      case InstructionType.speedWarning:
        return 'गति कम करें। गति सीमा ${instruction.speedLimit} किलोमीटर प्रति घंटा है';
      
      case InstructionType.trafficAhead:
        return 'आगे ट्रैफिक है। अनुमानित देरी: ${instruction.delayMinutes} मिनट';
      
      default:
        return 'वर्तमान रास्ते पर जारी रखें';
    }
  }

  String _formatInstructionTamil(NavigationInstruction instruction) {
    final distance = instruction.distance;
    final distanceText = distance < 1000
        ? '${distance.toInt()} மீட்டர்'
        : '${(distance / 1000).toStringAsFixed(1)} கிலோமீட்டர்';

    switch (instruction.type) {
      case InstructionType.turnLeft:
        return '$distanceText இல், இடப்புறம் திருப்பவும்';
      
      case InstructionType.turnRight:
        return '$distanceText இல், வலப்புறம் திருப்பவும்';
      
      case InstructionType.arrived:
        return 'நீங்கள் உங்கள் இலக்கை அடைந்துவிட்டீர்கள்';
      
      default:
        return 'தற்போதைய பாதையில் தொடரவும்';
    }
  }

  String _formatInstructionTelugu(NavigationInstruction instruction) {
    final distance = instruction.distance;
    final distanceText = distance < 1000
        ? '${distance.toInt()} మీటర్లు'
        : '${(distance / 1000).toStringAsFixed(1)} కిలోమీటర్లు';

    switch (instruction.type) {
      case InstructionType.turnLeft:
        return '$distanceText లో, ఎడమవైపు తిరగండి';
      
      case InstructionType.turnRight:
        return '$distanceText లో, కుడివైపు తిరగండి';
      
      case InstructionType.arrived:
        return 'మీరు మీ గమ్యాన్ని చేరుకున్నారు';
      
      default:
        return 'ప్రస్తుత రహదారిపై కొనసాగండి';
    }
  }

  Future<void> announceETAUpdate(int minutesRemaining, double distanceKm) async {
    if (!_isEnabled) return;

    String message;
    switch (_currentLanguage) {
      case VoiceLanguage.hindi:
        message = '$minutesRemaining मिनट में पहुंचेंगे। ${distanceKm.toStringAsFixed(1)} किलोमीटर शेष';
        break;
      case VoiceLanguage.tamil:
        message = '$minutesRemaining நிமிடங்களில் வருகை. ${distanceKm.toStringAsFixed(1)} கிலோமீட்டர் மீதம்';
        break;
      default:
        message = 'Arriving in $minutesRemaining minutes. ${distanceKm.toStringAsFixed(1)} kilometers remaining';
    }

    await speak(message);
  }

  void dispose() {
    _tts.stop();
  }
}

enum InstructionType {
  start,
  turnLeft,
  turnRight,
  goStraight,
  uTurn,
  roundabout,
  arrived,
  speedWarning,
  trafficAhead,
  routeRecalculation,
}

class NavigationInstruction {
  final InstructionType type;
  final double distance;
  final String? destination;
  final int? exitNumber;
  final int? speedLimit;
  final int? delayMinutes;
  final double? additionalDistance;

  const NavigationInstruction({
    required this.type,
    required this.distance,
    this.destination,
    this.exitNumber,
    this.speedLimit,
    this.delayMinutes,
    this.additionalDistance,
  });
}
