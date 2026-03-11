import 'package:flutter/foundation.dart';

import '../data/sample_data.dart';
import '../models/user_model.dart';

class UsersProvider extends ChangeNotifier {
  final List<UserModel> _users = SampleData.initialUsers();

  List<UserModel> get users => List.unmodifiable(_users);

  Set<String> get activeUserNames => _users.map((u) => u.userName).toSet();

  void removeUser(String id) {
    _users.removeWhere((user) => user.id == id);
    notifyListeners();
  }

  void resetUsers() {
    _users
      ..clear()
      ..addAll(SampleData.initialUsers());
    notifyListeners();
  }
}
