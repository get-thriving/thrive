// A fake of the generated WebAPI client, for the tests of loaders, actions and
// anything else that calls the WebAPI (ADR 0027).
//
// Every method of every service is a `vi.fn`, made the first time it is used.
// Until a test says what it returns, a call fails loudly, naming the method, so a
// test never passes on a call it did not expect:
//
//   apiClient.chores.choreLoad.mockResolvedValue({ chore, ... });
//   ...
//   expect(apiClient.chores.choreUpdate).toHaveBeenCalledWith({ ref_id: "1", ... });
import type { ApiClient } from "@jupiter/webapi-client";
import { type Mock, vi } from "vitest";

type FakeService<S> = {
  [M in keyof S]: S[M] extends (...args: infer A) => infer R
    ? Mock<(...args: A) => R>
    : S[M];
};

export type FakeApiClient = {
  [K in keyof ApiClient]: FakeService<ApiClient[K]>;
};

// Properties that are asked of any object (by `await`, by printing it) and that
// must not turn into methods.
const NOT_METHODS = new Set<PropertyKey>(["then", "toJSON", "asymmetricMatch"]);

function fakeService(serviceName: string): Record<PropertyKey, Mock> {
  const methods: Record<PropertyKey, Mock> = {};
  return new Proxy(methods, {
    get(target, methodName) {
      if (typeof methodName === "symbol" || NOT_METHODS.has(methodName)) {
        return undefined;
      }
      if (!(methodName in target)) {
        target[methodName] = vi.fn(() => {
          throw new Error(
            `Unexpected call to apiClient.${serviceName}.${methodName}: ` +
              "say what it returns, as with mockResolvedValue",
          );
        });
      }
      return target[methodName];
    },
  });
}

export function makeFakeApiClient(): FakeApiClient {
  const services: Record<PropertyKey, Record<PropertyKey, Mock>> = {};
  return new Proxy(services, {
    get(target, serviceName) {
      if (typeof serviceName === "symbol" || NOT_METHODS.has(serviceName)) {
        return undefined;
      }
      if (!(serviceName in target)) {
        target[serviceName] = fakeService(serviceName);
      }
      return target[serviceName];
    },
  }) as unknown as FakeApiClient;
}

// The one fake the module below hands out, shared by a test file and the code
// it tests. The setup resets its calls and what it returns after each test.
export const apiClient = makeFakeApiClient();
