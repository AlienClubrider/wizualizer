package example;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class SampleTest {
    @Test
    void exampleCase() {
        assertEquals(6, Sample.total(new int[] {1, 2, 3}));
    }
}
