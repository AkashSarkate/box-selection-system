Found 9 test(s).
Creating test database for alias 'default' ('file:memorydb_default?mode=memory&cache=shared')...
Operations to perform:
  Synchronize unmigrated apps: messages, staticfiles
  Apply all migrations: admin, auth, contenttypes, packing, sessions
Synchronizing apps without migrations:
  Creating tables...
    Running deferred SQL...
Running migrations:
  Applying contenttypes.0001_initial... OK
  Applying auth.0001_initial... OK
  Applying admin.0001_initial... OK
  Applying admin.0002_logentry_remove_auto_add... OK
  Applying admin.0003_logentry_add_action_flag_choices... OK
  Applying contenttypes.0002_remove_content_type_name... OK
  Applying auth.0002_alter_permission_name_max_length... OK
  Applying auth.0003_alter_user_email_max_length... OK
  Applying auth.0004_alter_user_username_opts... OK
  Applying auth.0005_alter_user_last_login_null... OK
  Applying auth.0006_require_contenttypes_0002... OK
  Applying auth.0007_alter_validators_add_error_messages... OK
  Applying auth.0008_alter_user_username_max_length... OK
  Applying auth.0009_alter_user_last_name_max_length... OK
  Applying auth.0010_alter_group_name_max_length... OK
  Applying auth.0011_update_proxy_permissions... OK
  Applying auth.0012_alter_user_first_name_max_length... OK
  Applying packing.0001_initial... OK
  Applying sessions.0001_initial... OK
System check identified no issues (0 silenced).
test_recommend_box_api_custom_items (packing.tests.APIEndpointTestCase.test_recommend_box_api_custom_items) ... ok
test_recommend_box_api_invalid_product (packing.tests.APIEndpointTestCase.test_recommend_box_api_invalid_product) ... ok
test_recommend_box_api_success (packing.tests.APIEndpointTestCase.test_recommend_box_api_success) ... ok
test_3d_spatial_rotation (packing.tests.PackingEngineTestCase.test_3d_spatial_rotation)
Poster tube length=28cm exceeds small box length=20cm, ... ok
test_cost_minimization (packing.tests.PackingEngineTestCase.test_cost_minimization)
When both Medium Box ($2.00) and Large Box ($4.50) fit the items, ... ok
test_fragile_buffering (packing.tests.PackingEngineTestCase.test_fragile_buffering)
Test that fragile products trigger buffer_ratio=1.10. ... ok
test_no_suitable_box_fits (packing.tests.PackingEngineTestCase.test_no_suitable_box_fits)
Huge item exceeding all inventory boxes returns None. ... ok
test_single_item_optimal_selection (packing.tests.PackingEngineTestCase.test_single_item_optimal_selection)
Test that small item picks the small box ($1.00) instead of larger/costlier boxes. ... ok
test_weight_capacity_violation (packing.tests.PackingEngineTestCase.test_weight_capacity_violation)
Dumbbell (6kg) fits small box volume, but violates small box max_weight (3kg). ... ok

----------------------------------------------------------------------
Ran 9 tests in 0.029s

OK
Destroying test database for alias 'default' ('file:memorydb_default?mode=memory&cache=shared')...
