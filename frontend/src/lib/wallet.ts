import type { CreateAppKit } from "@reown/appkit/react";
import type { AppKitNetwork } from "@reown/appkit/networks";
import { bscTestnet } from "@reown/appkit/networks";
import { WagmiAdapter } from "@reown/appkit-adapter-wagmi";

const projectId = import.meta.env.VITE_REOWN_PROJECT_ID;

if (!projectId) {
  throw new Error("VITE_REOWN_PROJECT_ID is missing from .env");
}

export const networks: [AppKitNetwork, ...AppKitNetwork[]] = [
  bscTestnet,
];

export const wagmiAdapter = new WagmiAdapter({
  networks,
  projectId,
});

export const appKitConfig = {
  adapters: [wagmiAdapter],
  networks,
  defaultNetwork: bscTestnet,
  projectId,
  metadata: {
    name: "Guaranty Tasks",
    description: "Guaranty Tasks Wallet Connection",
    url: window.location.origin,
    icons: [],
  },
} satisfies CreateAppKit;
