import java.awt.Robot;
import java.awt.Window;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;
import javax.imageio.ImageIO;

/** Test-only module observing the production launcher's existing main window. */
public class ReleaseLaunchProbe extends module.evolview.moderntreeviewer.IndependentModuleLoader {
    private static final java.util.concurrent.atomic.AtomicBoolean started = new java.util.concurrent.atomic.AtomicBoolean();
    @Override
    public egps2.modulei.IconBean getIcon() {
        return new module.evolview.moderntreeviewer.IndependentModuleLoader().getIcon();
    }

    public ReleaseLaunchProbe() {
        if (!started.compareAndSet(false, true)) return;
        String reportDirectory = System.getenv("EGPS_LAUNCH_REPORT");
        new Thread(() -> {
            try {
                Path output = Path.of(reportDirectory);
                Files.createDirectories(output);
                long deadline = System.nanoTime() + 120_000_000_000L;
                while (System.nanoTime() < deadline) {
                    for (Window window : Window.getWindows()) {
                        if (window.isShowing() && window instanceof egps2.frame.MyFrame) {
                            boolean development = Class.forName("egps2.Launcher").getField("isDev").getBoolean(null);
                            if (development) throw new IllegalStateException("Development mode enabled");
                            ImageIO.write(new Robot().createScreenCapture(window.getBounds()), "png", output.resolve("window.png").toFile());
                            Properties report = new Properties();
                            report.setProperty("java.home", System.getProperty("java.home"));
                            report.setProperty("os.arch", System.getProperty("os.arch"));
                            report.setProperty("production", "true");
                            try (var stream = Files.newOutputStream(output.resolve("passed.properties"))) {
                                report.store(stream, "Production main window observed");
                            }
                            System.exit(0);
                        }
                    }
                    Thread.sleep(250);
                }
                throw new IllegalStateException("Main window did not appear within 120 seconds");
            } catch (Throwable error) {
                error.printStackTrace();
                System.exit(1);
            }
        }, "release-launch-probe").start();
    }
}
