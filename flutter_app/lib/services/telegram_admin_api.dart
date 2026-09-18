import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import '../config/api_config.dart';
import '../models/telegram_admin_models.dart';

class TelegramAdminApi {
  TelegramAdminApi({http.Client? client}) : _client = client ?? http.Client();

  final http.Client _client;

  static const _timeout = Duration(milliseconds: 1200);
  static const Map<String, String> _headers = {
    'Content-Type': 'application/json',
    'ngrok-skip-browser-warning': 'true',
  };

  Future<bool> health() async {
    try {
      final response = await _client
          .get(Uri.parse('${ApiConfig.baseUrl}/status'), headers: _headers)
          .timeout(_timeout);
      if (response.statusCode != 200) return false;
      final decoded = jsonDecode(utf8.decode(response.bodyBytes));
      return decoded is Map && decoded['success'] == true;
    } catch (_) {
      return false;
    }
  }

  Future<ChannelInfo> getChannelInfo({
    int? channelId,
    bool refresh = false,
  }) async {
    final params = <String, String>{
      if (channelId != null) 'channel_id': '$channelId',
      if (refresh) 'refresh': '1',
    };
    final uri = Uri.parse(
      '${ApiConfig.baseUrl}/channel/info',
    ).replace(queryParameters: params.isEmpty ? null : params);
    final json = await _getMap(uri);
    return ChannelInfo.fromJson(json);
  }

  Future<List<AdminUser>> getAdmins() async {
    final json = await _getMap(Uri.parse('${ApiConfig.baseUrl}/admins'));
    final admins = (json['admins'] as List<dynamic>? ?? const []);
    return admins.map(_asMap).map(AdminUser.fromJson).toList(growable: false);
  }

  Future<List<ApiUser>> getUsers({
    int? channelId,
    bool includeAdmins = false,
    int limit = 400,
  }) async {
    final params = <String, String>{
      'limit': '$limit',
      'include_admins': includeAdmins ? '1' : '0',
      if (channelId != null) 'channel_id': '$channelId',
    };
    final uri = Uri.parse(
      '${ApiConfig.baseUrl}/users',
    ).replace(queryParameters: params);
    final json = await _getMap(uri);
    final users = (json['users'] as List<dynamic>? ?? const []);
    return users.map(_asMap).map(ApiUser.fromJson).toList(growable: false);
  }

  Future<List<InviteLink>> getInviteLinks({int? channelId}) async {
    final params = <String, String>{
      if (channelId != null) 'channel_id': '$channelId',
    };
    final uri = Uri.parse(
      '${ApiConfig.baseUrl}/invite-links',
    ).replace(queryParameters: params.isEmpty ? null : params);
    final json = await _getMap(uri);
    final links = (json['links'] as List<dynamic>? ?? const []);
    return links.map(_asMap).map(InviteLink.fromJson).toList(growable: false);
  }

  Future<List<LinkMember>> getLinkMembers(
    String link, {
    bool refresh = false,
  }) async {
    final encoded = Uri.encodeComponent(link);
    final json = await _getMap(
      Uri.parse(
        '${ApiConfig.baseUrl}/invite-links/$encoded/members${refresh ? '?fetch=1' : ''}',
      ),
    );
    final members = (json['members'] as List<dynamic>? ?? const []);
    return members.map(_asMap).map(LinkMember.fromJson).toList(growable: false);
  }

  Future<List<RecentAction>> getRecentActions() async {
    final json = await _getMap(
      Uri.parse('${ApiConfig.baseUrl}/recent-actions'),
    );
    final actions = (json['actions'] as List<dynamic>? ?? const []);
    return actions
        .map(_asMap)
        .map(RecentAction.fromJson)
        .toList(growable: false);
  }

  Future<Uint8List> getBytes(String url) async {
    final response = await _client
        .get(Uri.parse(ApiConfig.resolveUrl(url)), headers: _headers)
        .timeout(_timeout);
    if (response.statusCode != 200) {
      throw Exception('HTTP ${response.statusCode}');
    }
    return response.bodyBytes;
  }

  Future<Map<String, dynamic>> _getMap(Uri uri) async {
    final response = await _client
        .get(uri, headers: _headers)
        .timeout(_timeout);
    if (response.statusCode != 200) {
      throw Exception('Request failed: ${response.statusCode}');
    }

    final decoded = jsonDecode(utf8.decode(response.bodyBytes));
    if (decoded is! Map<String, dynamic>) {
      throw Exception('Unexpected response format');
    }
    if (decoded['success'] == false) {
      throw Exception(decoded['error']?.toString() ?? 'Unknown API error');
    }
    return decoded;
  }

  static Map<String, dynamic> _asMap(dynamic value) {
    if (value is Map<String, dynamic>) return value;
    if (value is Map) return Map<String, dynamic>.from(value);
    return const {};
  }
}
