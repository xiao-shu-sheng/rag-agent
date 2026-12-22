import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

import axios from "axios";

import { installAuthInterceptors } from "../src/api/auth-interceptors.js";
import { tokenStorage } from "../src/stores/tokens.js";

const expiredTokens = {
  access_token: "expired-access",
  refresh_token: "refresh-token",
  token_type: "bearer",
  expires_in: 900,
};
const freshTokens = {
  access_token: "fresh-access",
  refresh_token: "rotated-refresh-token",
  token_type: "bearer",
  expires_in: 900,
};

beforeEach(() => {
  const values = new Map();
  globalThis.window = {
    localStorage: {
      getItem: (key) => values.get(key) || null,
      setItem: (key, value) => values.set(key, value),
      removeItem: (key) => values.delete(key),
    },
  };
  tokenStorage.clear();
});

test("concurrent 401 responses share one refresh and retry with the new access token", async () => {
  tokenStorage.save(expiredTokens);
  const authorizations = [];
  const client = createClient((config) => {
    authorizations.push(config.headers.Authorization);
    if (config.headers.Authorization === "Bearer fresh-access") return success(config);
    throw unauthorized(config);
  });
  let refreshCount = 0;
  installAuthInterceptors(
    client,
    async (refreshToken) => {
      refreshCount += 1;
      assert.equal(refreshToken, "refresh-token");
      await new Promise((resolve) => setTimeout(resolve, 10));
      return freshTokens;
    },
    () => assert.fail("valid refreshed session must not be cleared"),
  );

  const responses = await Promise.all([client.get("/first"), client.get("/second")]);

  assert.deepEqual(responses.map((response) => response.data), [{ ok: true }, { ok: true }]);
  assert.equal(refreshCount, 1);
  assert.deepEqual(authorizations, [
    "Bearer expired-access",
    "Bearer expired-access",
    "Bearer fresh-access",
    "Bearer fresh-access",
  ]);
  assert.equal(tokenStorage.getRefreshToken(), "rotated-refresh-token");
});

test("failed refresh clears the saved session and reports unauthorized", async () => {
  tokenStorage.save(expiredTokens);
  const client = createClient((config) => {
    throw unauthorized(config);
  });
  let unauthorizedCount = 0;
  installAuthInterceptors(
    client,
    async () => {
      throw new Error("refresh expired");
    },
    () => {
      unauthorizedCount += 1;
    },
  );

  await assert.rejects(client.get("/private"), /refresh expired/);
  assert.equal(unauthorizedCount, 1);
  assert.equal(tokenStorage.hasSession(), false);
});

test("authentication endpoints do not trigger a token refresh", async () => {
  tokenStorage.save(expiredTokens);
  const client = createClient((config) => {
    throw unauthorized(config);
  });
  let refreshCount = 0;
  installAuthInterceptors(
    client,
    async () => {
      refreshCount += 1;
      return freshTokens;
    },
    () => assert.fail("login errors must not clear an existing session"),
  );

  await assert.rejects(client.post("/auth/sessions", {}, { skipAuth: true }));
  assert.equal(refreshCount, 0);
  assert.equal(tokenStorage.getRefreshToken(), "refresh-token");
});

function createClient(adapter) {
  return axios.create({ adapter: async (config) => adapter(config) });
}

function success(config) {
  return {
    data: { ok: true },
    status: 200,
    statusText: "OK",
    headers: {},
    config,
  };
}

function unauthorized(config) {
  const response = {
    data: { detail: "访问令牌无效或已过期" },
    status: 401,
    statusText: "Unauthorized",
    headers: {},
    config,
  };
  return new axios.AxiosError("Unauthorized", "ERR_BAD_REQUEST", config, null, response);
}
