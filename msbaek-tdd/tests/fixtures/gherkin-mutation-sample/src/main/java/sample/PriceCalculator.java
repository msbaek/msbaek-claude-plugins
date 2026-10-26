package sample;

// Minimal SUT for the Gherkin mutation spike fixture.
public class PriceCalculator {

    public static long total(long unitPrice, int quantity) {
        return unitPrice * quantity;
    }
}
