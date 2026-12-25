using GameNetcodeStuff;
using UnityEngine;

namespace Dan.MoreScrapItems;

// Leans the local player's view back while drinking. The game's own look angle (cameraUp) is synced and
// clamped, so it stays untouched: the lean goes on top after each LateUpdate and comes off before the next.
internal static class HeadLean
{
    private const float MaxPitch = 88f;
    private static object? source;
    private static PlayerControllerB? player;
    private static float degrees;

    // Set only while the lean is applied.
    private static Transform? camera, visor;
    private static Quaternion cameraRest, cameraWritten, visorRest, visorWritten;
    private static Vector3 visorPositionRest, visorPositionWritten;

    // Degrees the view leans back right now, for the holding test.
    public static float Applied { get; private set; }
    public static bool Active => camera != null || source != null;

    public static void Track() => On.GameNetcodeStuff.PlayerControllerB.LateUpdate += LateUpdate;

    public static void Set(object drink, PlayerControllerB drinker, float back)
    {
        source = drink;
        player = drinker;
        degrees = back;
    }

    public static void Release(object drink)
    {
        if (!ReferenceEquals(source, drink)) return;
        var drinker = player;
        source = null;
        player = null;
        bool hadCamera = camera != null;
        Restore();
        if (hadCamera && drinker != null && !drinker.isPlayerDead) PlaceArms(drinker);
    }

    private static void LateUpdate(On.GameNetcodeStuff.PlayerControllerB.orig_LateUpdate original, PlayerControllerB self)
    {
        if (source == null || !ReferenceEquals(self, player))
        {
            original(self);
            return;
        }
        Restore();
        original(self);
        if (source == null || !self.IsOwner || !self.isPlayerControlled || self.isPlayerDead) return;
        Lean(self);
        PlaceArms(self);
    }

    private static void Lean(PlayerControllerB self)
    {
        var view = self.gameplayCamera.transform;
        cameraRest = view.localRotation;
        // The player may already look almost straight up or down.
        float up = Mathf.Asin(Mathf.Clamp((cameraRest * Vector3.forward).y, -1, 1)) * Mathf.Rad2Deg;
        float lean = Mathf.Clamp(degrees, Mathf.Min(0, -MaxPitch - up), Mathf.Max(0, MaxPitch - up));
        var target = self.localVisorTargetPoint;
        var before = target.rotation;
        view.localRotation = cameraRest * Quaternion.Euler(-lean, 0, 0);
        cameraWritten = view.localRotation;
        camera = view;
        Applied = lean;
        // The helmet was placed for the view without the lean.
        visor = self.localVisor;
        visorRest = visor.localRotation;
        visorPositionRest = visor.localPosition;
        visor.position = target.position;
        visorPositionWritten = visor.localPosition;
        visor.rotation = target.rotation * Quaternion.Inverse(before) * visor.rotation;
        visorWritten = visor.localRotation;
    }

    private static void Restore()
    {
        if (camera != null && camera.localRotation.Equals(cameraWritten)) camera.localRotation = cameraRest;
        if (visor != null && visor.localRotation.Equals(visorWritten)) visor.localRotation = visorRest;
        if (visor != null && visor.localPosition.Equals(visorPositionWritten)) visor.localPosition = visorPositionRest;
        camera = visor = null;
        Applied = 0;
    }

    // As at the end of the game's LateUpdate.
    private static void PlaceArms(PlayerControllerB self)
    {
        if (self.inSpecialInteractAnimation || !self.localArmsMatchCamera) return;
        self.localArmsTransform.position = self.cameraContainerTransform.position + self.gameplayCamera.transform.up * -.5f;
        self.playerModelArmsMetarig.rotation = self.localArmsRotationTarget.rotation;
    }
}
