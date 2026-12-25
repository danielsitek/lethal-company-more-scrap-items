using GameNetcodeStuff;
using Unity.Netcode;
using UnityEngine;

namespace Dan.MoreScrapItems;

// A mug of coffee: five sips, and each one costs a part of the price. The click travels through the game's
// own item use, so every client changes the sips and the price at once and plays the gesture on its copy.
// Late joiners get the sips in the spawn message; ship saves keep them in a ShipItemStore.
public sealed class CoffeeMugProp : GrippedProp
{
    private const float BlendTime = .15f;
    private const float PitchSpread = .05f;

    // Set by the plugin; only the host calls it. The number of sips left in a mug that is just appearing.
    internal static System.Func<int> FirstSips = () => MugCoffee.FullSips;

    [SerializeField] private CoffeeDisc disc = null!;
    [SerializeField] private CoffeeSteam steam = null!;
    [SerializeField] private AudioSource voice = null!;     // separate, so that its pitch cannot change the drop sound
    [SerializeField] private AudioClip[] sipClips = null!;
    [SerializeField] private AudioClip emptyClip = null!;
    private int sips = -1;                                  // unknown until spawned
    private int? collectedDay;

    private PlayerControllerB? drinker;                     // only while a gesture runs
    private bool emptyGesture, sounded, ownsInput;
    private int sipsBefore;
    private float gestureTime, weight;

    public int SipsLeft => sips < 0 ? MugCoffee.FullSips : sips;
    public bool Drinking => drinker is not null;
    public bool GestureShown => Grip.GestureActive;
    public bool CoffeeVisible => disc.Visible;
    public bool SteamVisible => steam.Visible;

    public void Configure(HandGrip handGrip, CoffeeDisc coffee, CoffeeSteam coffeeSteam, AudioSource drinkingVoice,
        AudioClip[] sipSounds, AudioClip emptySound)
    {
        Configure(handGrip);
        disc = coffee;
        steam = coffeeSteam;
        voice = drinkingVoice;
        sipClips = sipSounds;
        emptyClip = emptySound;
        useCooldown = Mathf.Max(MugMotion.SipDuration, MugMotion.EmptyDuration);
    }

    private void EnsureSips()
    {
        if (sips < 0) sips = Mathf.Clamp(FirstSips(), 0, MugCoffee.FullSips);
    }

    public override void OnNetworkSpawn()
    {
        if (IsServer) EnsureSips();
        base.OnNetworkSpawn();
    }

    protected override void OnSynchronize<T>(ref BufferSerializer<T> serializer)
    {
        if (serializer.IsWriter) EnsureSips();
        byte value = (byte)SipsLeft;
        serializer.SerializeValue(ref value);
        if (serializer.IsReader) sips = Mathf.Min(value, MugCoffee.FullSips);
        base.OnSynchronize(ref serializer);
    }

    public override void ItemActivate(bool used, bool buttonDown = true)
    {
        base.ItemActivate(used, buttonDown);
        if (!buttonDown) return;
        StopDrinking();         // on a slow connection the previous gesture may still be running here
        sipsBefore = SipsLeft;
        emptyGesture = sipsBefore == 0;
        var player = Holder();
        if (!emptyGesture)
        {
            int price = scrapValue;
            SetScrapValue(MugCoffee.PriceAfterSip(price, sipsBefore));
            sips = sipsBefore - 1;
            LowerTotals(price - scrapValue, player);
        }
        if (player == null || !CanDrink(player)) return;
        drinker = player;
        gestureTime = 0;
        weight = 1;
        sounded = false;
        // The game's own cooldown has one fixed length for both gestures.
        currentUseCooldown = Duration;
        ownsInput = IsOwner && player == GameNetworkManager.Instance.localPlayerController;
        if (ownsInput) player.activatingItem = true;        // no scrolling or dropping halfway
    }

    // SetItemInElevator calls this on each client as soon as it adds the price. The player
    // can drink before dropping the mug, when scrapDroppedInShip doesn't contain it yet.
    public override void OnBroughtToShip()
    {
        base.OnBroughtToShip();
        collectedDay ??= StartOfRound.Instance?.gameStats?.daysSpent;
    }

    // EndOfGame calls this on every peer, but v81 only marks surviving items on the host.
    // Mirror that flag before the next trip out of the ship. Otherwise SetItemInElevator
    // subtracts and re-adds an old mug at two different prices if someone drinks outside.
    internal static void EndRound(On.RoundManager.orig_DespawnPropsAtEndOfRound original,
        RoundManager level, bool despawnAllItems)
    {
        original(level, despawnAllItems);
        if (level.IsServer || despawnAllItems) return;
        // The host despawns everything it didn't keep. A client's ship flags can lag behind.
        foreach (var mug in FindObjectsByType<CoffeeMugProp>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            if (mug.IsSpawned) mug.scrapPersistedThroughRounds = true;
    }

    private void LowerTotals(int drop, PlayerControllerB? player)
    {
        var level = RoundManager.Instance;
        if (!isInShipRoom || scrapPersistedThroughRounds || level == null) return;
        // EndOfGame advances daysSpent before it finishes processing the surviving scrap.
        var round = StartOfRound.Instance;
        if (!collectedDay.HasValue || round == null || collectedDay != round.gameStats?.daysSpent) return;
        level.scrapCollectedInLevel -= drop;
        var stats = round.gameStats?.allPlayerStats;
        if (player != null && stats != null && player.playerClientId < (ulong)stats.Length && stats[player.playerClientId] != null)
            stats[player.playerClientId].profitable -= drop;
        if (HUDManager.Instance != null) HUDManager.Instance.SetQuota(level.scrapCollectedInLevel);
    }

    private float Duration => emptyGesture ? MugMotion.EmptyDuration : MugMotion.SipDuration;

    // playerHeldBy is missing for late joiners.
    private PlayerControllerB? Holder()
    {
        if (playerHeldBy != null) return playerHeldBy;
        return parentObject == null ? null : parentObject.GetComponentInParent<PlayerControllerB>();
    }

    private bool CanDrink(PlayerControllerB player) =>
        isHeld && !isPocketed && !deactivated && parentObject != null && !player.isPlayerDead
        && (parentObject == player.localItemHolder || parentObject == player.serverItemHolder);

    // The only way out of a gesture, whatever ended it. Safe to call at any time.
    private void StopDrinking()
    {
        if (drinker is null) return;
        var player = drinker;
        drinker = null;
        Grip.SetGesture(default, 0);
        HeadLean.Release(this);
        if (ownsInput && player != null) player.activatingItem = false;
        ownsInput = false;
        currentUseCooldown = 0;
        if (gestureTime < Duration && voice != null) voice.Stop();
    }

    private void Drink()
    {
        if (drinker is null) return;
        if (drinker == null || !CanDrink(drinker) || Holder() != drinker)
        {
            StopDrinking();
            return;
        }
        gestureTime += Time.deltaTime;
        // Ladders, levers and enemies take over the arm and the view.
        bool busy = drinker.inSpecialInteractAnimation || drinker.isClimbingLadder;
        weight = Mathf.MoveTowards(weight, busy ? 0 : 1, Time.deltaTime / BlendTime);
        if (gestureTime >= Duration || weight <= 0)
        {
            StopDrinking();
            return;
        }
        if (!sounded && gestureTime >= (emptyGesture ? MugMotion.EmptyMoment : MugMotion.SipMoment))
        {
            sounded = true;
            PlayVoice();
        }
        var pose = MugMotion.Evaluate(emptyGesture, sipsBefore, gestureTime);
        Grip.SetGesture(pose, weight);
        if (ownsInput) HeadLean.Set(this, drinker, pose.HeadBack * weight);
    }

    private void PlayVoice()
    {
        // The sips left choose the clip and the pitch, so everybody hears the same.
        var clip = emptyGesture ? emptyClip : sipClips[sipsBefore % sipClips.Length];
        voice.pitch = 1 + PitchSpread * ((sipsBefore * 3 + (int)(NetworkObjectId % 5)) % 5 - 2) / 2;
        voice.PlayOneShot(clip);
        WalkieTalkie.TransmitOneShotAudio(voice, clip);
    }

    // The coffee on screen follows the gesture; the count has already changed.
    private float Fill()
    {
        if (drinker is null || emptyGesture) return (float)SipsLeft / MugCoffee.FullSips;
        float drunk = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(MugMotion.SipMoment, MugMotion.SipEnd, gestureTime));
        return (sipsBefore - drunk) / MugCoffee.FullSips;
    }

    public override void LateUpdate()
    {
        Drink();
        base.LateUpdate();
        SettleInHand();
        float fill = Fill();
        float pour = drinker is null ? 0 : weight * Mathf.SmoothStep(0, 1, Mathf.Min(gestureTime, Duration - gestureTime) / .4f);
        disc.Refresh(fill, pour, Time.deltaTime);
        // Destroyed renderers belong to an item the game has used up.
        // The HUD shows a collected item as a hologram: an unspawned copy that keeps everything but this component.
        bool shown = IsSpawned && !isPocketed && mainObjectRenderer != null && mainObjectRenderer.enabled;
        steam.Refresh(shown && fill > 0 ? Mathf.Min(1, fill * 10) * (.4f + .6f * fill) : 0, disc.Sunk, Time.deltaTime);
    }

    // The hand other players see carries its anchor a little differently, and the handle is too thin to hide that.
    private void SettleInHand()
    {
        if (!isHeld || isPocketed || parentObject == null) return;
        var player = Holder();
        if (player != null && parentObject == player.serverItemHolder)
            MugGrip.SettleInThirdPerson(transform, parentObject, itemProperties.positionOffset, itemProperties.rotationOffset);
    }

    public override void PocketItem()
    {
        StopDrinking();
        base.PocketItem();
    }

    public override void DiscardItem()
    {
        StopDrinking();
        base.DiscardItem();
    }

    public override void OnNetworkDespawn()
    {
        StopDrinking();
        base.OnNetworkDespawn();
    }

    private void OnDisable()
    {
        StopDrinking();
        if (steam != null) steam.Hide();
    }
}
