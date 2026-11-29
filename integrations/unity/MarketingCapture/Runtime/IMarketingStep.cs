namespace GameMarketingKit.Capture
{
    /// <summary>
    /// One action a capture script can perform, addressed by its <see cref="Op"/> name in a step line
    /// ("120 drag Saitama 4.2 2.4 12"). Implement this in the game's own assembly to call the same methods the
    /// game's UI calls (catalog drag, card tap, fire button...). Log what happened with
    /// <see cref="MarketingCaptureSession.LogEvent"/> and move the pointer with <see cref="MarketingCaptureSession.Pointer"/>
    /// so the edit can draw the hand from recorded telemetry.
    /// </summary>
    public interface IMarketingStep
    {
        /// <summary>Lower-case operation name used in step files.</summary>
        string Op { get; }

        /// <summary>Runs at the scheduled output frame. <paramref name="args"/> excludes the frame and op.</summary>
        void Execute(MarketingCaptureSession session, string[] args);
    }
}
