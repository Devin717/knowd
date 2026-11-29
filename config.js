// Your Supabase project. The publishable key is safe to be public.
// NEVER put the secret / service_role key here, or your Stripe secret key.
window.KNOWD_CONFIG = {
  url: "https://wmizhkqayeddrluyamhb.supabase.co",
  key: "sb_publishable_lQqYlTXAAIM1r-vaqkGxuA_dq9SVYs7",
  // Stripe checkout links (test mode). These are public and safe to share.
  stripe: {
    family: {
      monthly: "https://buy.stripe.com/test_dRm00l50E7JsaEYb6U04800",
      yearly: "https://buy.stripe.com/test_fZu6oJfFie7QcN6b6U04801"
    },
    caregiver: {
      monthly: "https://buy.stripe.com/test_aFacN7ct64xg3cwej604802",
      yearly: "https://buy.stripe.com/test_dRmfZjdxa3tc8wQ0sg04803"
    },
    portal: "https://billing.stripe.com/p/login/test_dRm00l50E7JsaEYb6U04800"
  }
};
