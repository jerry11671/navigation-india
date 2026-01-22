import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/services/support_service.dart';

class ChatState {
  const ChatState({
    this.messages = const <SupportChatHistoryMessage>[],
    this.isEscalated = false,
    this.awaitingEscalationDescription = false,
    this.busy = false,
    this.lastError,
  });

  final List<SupportChatHistoryMessage> messages;
  final bool isEscalated;
  final bool awaitingEscalationDescription;
  final bool busy;
  final String? lastError;

  ChatState copyWith({
    List<SupportChatHistoryMessage>? messages,
    bool? isEscalated,
    bool? awaitingEscalationDescription,
    bool? busy,
    String? lastError,
  }) {
    return ChatState(
      messages: messages ?? this.messages,
      isEscalated: isEscalated ?? this.isEscalated,
      awaitingEscalationDescription:
          awaitingEscalationDescription ?? this.awaitingEscalationDescription,
      busy: busy ?? this.busy,
      lastError: lastError,
    );
  }
}

enum _ChatIntent {
  earnings,
  incentives,
  docUpload,
}

class ChatController extends StateNotifier<ChatState> {
  ChatController({required SupportService supportService})
      : _supportService = supportService,
        super(const ChatState());

  final SupportService _supportService;

  static final RegExp _safetyRegex = RegExp(
    r'(accident|emergency|police|harassment|SOS|threat)',
    caseSensitive: false,
  );

  static final RegExp _sentimentRegex = RegExp(
    r'(stupid|useless|scam|fraud|cheat|idiot|money|unpaid)',
    caseSensitive: false,
  );

  static const String _fallbackMessage =
      'I can help with Earnings, Incentives, or Docs. For complex issues, please describe to escalate.';

  _ChatIntent? _detectIntent(String message) {
    final normalized = message.trim().toLowerCase();

    if (normalized.contains('earning') ||
        normalized.contains('earnings') ||
        normalized.contains('wallet') ||
        normalized.contains('payout') ||
        normalized.contains('pay out')) {
      return _ChatIntent.earnings;
    }

    if (normalized.contains('incentive') ||
        normalized.contains('bonus') ||
        normalized.contains('promo') ||
        normalized.contains('promotion') ||
        normalized.contains('quest')) {
      return _ChatIntent.incentives;
    }

    if (normalized.contains('doc') ||
        normalized.contains('document') ||
        normalized.contains('upload') ||
        normalized.contains('verify') ||
        normalized.contains('verification') ||
        normalized.contains('license') ||
        normalized.contains('photo') ||
        normalized.contains('picture')) {
      return _ChatIntent.docUpload;
    }

    return null;
  }

  void _addBotMessage(String content) {
    final nextMessages = List<SupportChatHistoryMessage>.from(state.messages)
      ..add(
        SupportChatHistoryMessage(
          role: SupportChatRole.bot,
          content: content,
          ts: DateTime.now(),
        ),
      );

    state = state.copyWith(messages: nextMessages);
  }

  Future<void> _escalate({
    required String trigger,
    required String userMessage,
    required String botMessage,
  }) async {
    if (state.busy) return;

    final connectingMessages = List<SupportChatHistoryMessage>.from(state.messages)
      ..add(
        SupportChatHistoryMessage(
          role: SupportChatRole.bot,
          content: botMessage,
          ts: DateTime.now(),
        ),
      );

    state = state.copyWith(
      messages: connectingMessages,
      busy: true,
      lastError: null,
    );

    try {
      await _supportService.escalateChat(
        message: userMessage,
        trigger: trigger,
        history: connectingMessages,
      );

      state = state.copyWith(
        busy: false,
        isEscalated: true,
        awaitingEscalationDescription: false,
      );
    } catch (e) {
      final failedMessages = List<SupportChatHistoryMessage>.from(connectingMessages)
        ..add(
          SupportChatHistoryMessage(
            role: SupportChatRole.bot,
            content: 'I could not reach Support right now. Please try again.',
            ts: DateTime.now(),
          ),
        );

      state = state.copyWith(
        messages: failedMessages,
        busy: false,
        lastError: e.toString(),
      );
    }
  }

  Future<void> sendMessage(String rawMessage) async {
    final message = rawMessage.trim();
    if (message.isEmpty) return;

    if (state.busy) return;

    final nextMessages = List<SupportChatHistoryMessage>.from(state.messages)
      ..add(
        SupportChatHistoryMessage(
          role: SupportChatRole.user,
          content: message,
          ts: DateTime.now(),
        ),
      );

    state = state.copyWith(messages: nextMessages, lastError: null);

    if (state.isEscalated) {
      _addBotMessage('Support has been notified. Please wait.');
      return;
    }

    if (_safetyRegex.hasMatch(message)) {
      await _escalate(
        trigger: 'safety',
        userMessage: message,
        botMessage: '🚨 Emergency detected. Priority Support alerted.',
      );
      return;
    }

    if (_sentimentRegex.hasMatch(message)) {
      await _escalate(
        trigger: 'sentiment',
        userMessage: message,
        botMessage: 'Connecting you to a Finance Specialist.',
      );
      return;
    }

    final intent = _detectIntent(message);
    if (intent != null) {
      switch (intent) {
        case _ChatIntent.earnings:
          _addBotMessage('Check your Wallet tab for daily breakdowns.');
          break;
        case _ChatIntent.incentives:
          _addBotMessage('Incentives are calculated daily at midnight.');
          break;
        case _ChatIntent.docUpload:
          _addBotMessage('Ensure photos are clear and under 5MB.');
          break;
      }

      state = state.copyWith(awaitingEscalationDescription: false);
      return;
    }

    if (state.awaitingEscalationDescription) {
      await _escalate(
        trigger: 'default',
        userMessage: message,
        botMessage: 'Connecting you to Support now.',
      );
      return;
    }

    _addBotMessage(_fallbackMessage);
    state = state.copyWith(awaitingEscalationDescription: true);
  }
}

final chatControllerProvider =
    StateNotifierProvider<ChatController, ChatState>((ref) {
  final supportService = ref.read(supportServiceProvider);
  return ChatController(supportService: supportService);
});
