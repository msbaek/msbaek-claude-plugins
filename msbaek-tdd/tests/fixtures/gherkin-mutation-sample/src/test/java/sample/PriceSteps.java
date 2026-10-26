package sample;

import io.cucumber.java.en.Given;
import io.cucumber.java.en.Then;
import io.cucumber.datatable.DataTable;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;

// Step definitions for the Gherkin mutation spike fixture.
// Regex steps must be anchored with ^...$, otherwise cucumber-java misreads them
// as Cucumber Expressions and every step becomes undefined (see cucumber-acceptance
// skill Environment Notes).
// Note: a single @Given annotation matches both "Given" and "And" lines in the
// .feature file — the Gherkin keyword is not enforced against the annotation type.
public class PriceSteps {

    private long unitPrice;
    private int quantity;

    @Given("^단가 ([\\d,]+)엔인 상품 (-?\\d+)건이 담겨 있다$")
    public void 단가와_수량이_담겨있다(String unitPriceText, int quantity) {
        this.unitPrice = parseAmount(unitPriceText);
        this.quantity = quantity;
    }

    // Value is captured but intentionally never used — this step is the fixture's
    // "designed survived" case: Gherkin mutation on this literal must not change
    // the outcome (mutator-spec.md의 survived 분류 검증용).
    @Given("^회원 등급이 \"(.+)\"이다$")
    public void 회원_등급이_주어진다(String grade) {
        // intentionally unused
    }

    @Then("^합계는 ([\\d,]+)엔이다$")
    public void 합계를_검증한다(String expectedTotalText) {
        long expectedTotal = parseAmount(expectedTotalText);
        assertEquals(expectedTotal, PriceCalculator.total(unitPrice, quantity));
    }

    @Then("^다음 주문의 합계가 표와 같다$")
    public void 결정표의_합계를_검증한다(DataTable dataTable) {
        List<Map<String, String>> rows = dataTable.asMaps(String.class, String.class);
        for (Map<String, String> row : rows) {
            long rowUnitPrice = parseAmount(row.get("단가"));
            int rowQuantity = Integer.parseInt(row.get("수량"));
            long expectedTotal = parseAmount(row.get("합계"));
            assertEquals(expectedTotal, PriceCalculator.total(rowUnitPrice, rowQuantity));
        }
    }

    private static long parseAmount(String text) {
        return Long.parseLong(text.replace(",", ""));
    }
}
