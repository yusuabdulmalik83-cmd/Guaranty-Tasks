import { QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { WagmiProvider } from "wagmi";
import { AppKitProvider, createAppKit } from "@reown/appkit/react";
import { AdminApp } from "@/AdminApp";
import { AuthProvider } from "@/context/AuthContext";
import { queryClient } from "@/lib/queryClient";
import { appKitConfig, wagmiAdapter } from "@/lib/wallet";
import "@/index.css";

createAppKit(appKitConfig);

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <WagmiProvider config={wagmiAdapter.wagmiConfig}>
      <QueryClientProvider client={queryClient}>
        <AppKitProvider {...appKitConfig}>
          <BrowserRouter>
            <AuthProvider>
              <AdminApp />
            </AuthProvider>
          </BrowserRouter>
        </AppKitProvider>
      </QueryClientProvider>
    </WagmiProvider>
  </StrictMode>,
);
