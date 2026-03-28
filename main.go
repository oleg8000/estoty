package main

import (
	"context"
	"database/sql"
	"encoding/json"

	"github.com/heroiclabs/nakama-common/runtime"
)

func InitModule(ctx context.Context, logger runtime.Logger, db *sql.DB, nk runtime.NakamaModule, initializer runtime.Initializer) error {
	if err := initializer.RegisterRpc("update_metadata", rpcUpdateMetadata); err != nil {
		return err
	}
	if err := initializer.RegisterRpc("get_game_config", rpcGetGameConfig); err != nil {
		return err
	}
	if err := initializer.RegisterRpc("s2s_action", rpcServerOnlyAction); err != nil {
		return err
	}
	logger.Info("Estoty module loaded successfully")
	return nil
}

func rpcUpdateMetadata(ctx context.Context, logger runtime.Logger, db *sql.DB, nk runtime.NakamaModule, payload string) (string, error) {
	userID, ok := ctx.Value(runtime.RUNTIME_CTX_USER_ID).(string)
	if !ok || userID == "" {
		return "", runtime.NewError("authentication required", 16) // UNAUTHENTICATED
	}

	var newFields map[string]any
	if err := json.Unmarshal([]byte(payload), &newFields); err != nil {
		return "", runtime.NewError("invalid JSON payload", 3) // INVALID_ARGUMENT
	}

	account, err := nk.AccountGetId(ctx, userID)
	if err != nil {
		return "", runtime.NewError("failed to get account", 13) // INTERNAL
	}

	merged := make(map[string]any)
	if account.User.Metadata != "" {
		if err := json.Unmarshal([]byte(account.User.Metadata), &merged); err != nil {
			return "", runtime.NewError("failed to parse existing metadata", 13)
		}
	}

	for k, v := range newFields {
		merged[k] = v
	}

	if err := nk.AccountUpdateId(ctx, userID, "", merged, "", "", "", "", ""); err != nil {
		return "", runtime.NewError("failed to update account", 13)
	}

	resp, _ := json.Marshal(map[string]any{
		"success":  true,
		"metadata": merged,
	})
	return string(resp), nil
}

func rpcGetGameConfig(ctx context.Context, logger runtime.Logger, db *sql.DB, nk runtime.NakamaModule, payload string) (string, error) {
	config := map[string]any{
		"welcome_message": "Welcome to Estoty!",
		"xp_rate":         1.5,
		"rarity_options":  []string{"common", "uncommon", "rare", "epic", "legendary"},
	}
	resp, _ := json.Marshal(config)
	return string(resp), nil
}

func rpcServerOnlyAction(ctx context.Context, logger runtime.Logger, db *sql.DB, nk runtime.NakamaModule, payload string) (string, error) {
	userID, ok := ctx.Value(runtime.RUNTIME_CTX_USER_ID).(string)
	if ok && userID != "" {
		return "", runtime.NewError("server-only action: client calls not allowed", 7) // PERMISSION_DENIED
	}
	return "", nil
}
