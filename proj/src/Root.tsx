import React from "react";
import { Composition } from "remotion";
import { BridgeShort, BRIDGE_FRAMES } from "./videos/bridge/Bridge";
import { CuringShort, CURING_FRAMES } from "./videos/curing/Curing";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="BridgeShort"
        component={BridgeShort}
        durationInFrames={BRIDGE_FRAMES}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="CuringShort"
        component={CuringShort}
        durationInFrames={CURING_FRAMES}
        fps={30}
        width={1080}
        height={1920}
      />
    </>
  );
};
