/* Tapsolutely — Privacy Policy and Terms of Service.
   Used inside the app AND by privacy.html / terms.html (the links you give Apple and Google).
   Fill in the 4 details below, then upload this file. Have a lawyer review before launch. */
(function(){
const CO = {
  company: "[Company legal name]",          // e.g. "Tapsolutely LLC" or your full legal name
  address: "[Mailing address]",             // a business address or P.O. box
  email:   "[support email]",               // e.g. support@yourdomain.com
  state:   "[State]",                       // e.g. "Georgia"
  updated: "November 30, 2026"
};
const privacy = `<h1>Privacy Policy</h1><p class="eff">Last updated ${CO.updated}</p>
<h4>The short version</h4><p>Tapsolutely logs when someone in your home taps a sticker. We collect only what we need to run that. We never sell your data and we don't show ads.</p>
<h4>What we collect</h4><ul>
<li><b>Account info:</b> your first name, email and password (stored encrypted, never in plain text).</li>
<li><b>Your home:</b> its name, who's in it, and each member's role.</li>
<li><b>Stickers and taps:</b> sticker names, schedules, reminders, and a log of who tapped what and when.</li>
<li><b>Kids' accounts:</b> a first name, optional age, a PIN (stored encrypted), chores, stars, rewards and the chore photos a child submits.</li>
<li><b>Messages</b> you send us for help or feedback.</li>
<li><b>Device info</b> needed for notifications, such as a push token.</li>
<li><b>Purchases:</b> payments are handled by Stripe (or Apple or Google if you subscribe in their app stores). We see your plan and billing status, never your full card number.</li></ul>
<h4>What we don't collect</h4><p>We don't track your location, read your contacts, or use your camera for anything except a photo you choose to take. A Tapsolutely sticker only holds a link; it stores no personal information.</p>
<h4>How we use it</h4><ul><li>To show your home's activity to the people in your home.</li><li>To send the reminders and alerts you turn on.</li><li>To keep accounts secure and prevent abuse.</li><li>To answer your messages and improve Tapsolutely using overall, de-identified trends.</li></ul>
<h4>Who can see it</h4><p>Members of your home see your home's stickers, taps and kids' chores. Chore photos are visible only to that home's adults and the child who took them. We share data only with service providers that help us run Tapsolutely (Supabase for hosting and database, Stripe for payments, and our email and notification providers) under terms that limit how they use it, or when the law requires it.</p>
<h4>Children's privacy</h4><p>Tapsolutely accounts are for adults 18 and older. Children can use Tapsolutely only through a kid profile created by their parent or legal guardian, who must give consent first. For children under 13 we follow the Children's Online Privacy Protection Act (COPPA). We collect only what's listed above for kid profiles. Kids can't message anyone, can't post publicly, and see no ads. Parents can review, change or delete their child's information any time from the Family tab, or by emailing us.</p>
<h4>Photos</h4><p>Chore photos are deleted automatically 90 days after a parent reviews them. Removing a kid profile deletes that child's photos right away.</p>
<h4>Keeping and deleting data</h4><p>We keep your data while your account is open. You can delete your account any time in Settings → Delete account, or at the delete-account page on our website. Deleting your account cancels any subscription you manage, permanently removes your account and taps, and deletes any home where you're the only adult (including its kid profiles and photos). If other adults share your home, the next adult becomes its owner and the home stays for them. Backups are cleared within 30 days. We may keep limited billing records where the law requires it.</p>
<h4>Your rights</h4><p>Depending on where you live (for example California or the EU), you may have the right to access, correct, delete or move your data and to object to some uses. Email us and we'll respond within the time the law requires.</p>
<h4>Security</h4><p>We use encryption in transit, access controls and per-home data separation. No system is perfect, so we'll tell you promptly if a breach affects you.</p>
<h4>Changes</h4><p>If we make material changes, we'll tell you in the app or by email before they take effect.</p>
<h4>Contact</h4><p>${CO.company}, ${CO.address}. Email: ${CO.email}</p>`;
const terms = `<h1>Terms of Service</h1><p class="eff">Last updated ${CO.updated}</p>
<h4>1. Using Tapsolutely</h4><p>By creating an account you agree to these Terms and our Privacy Policy. You must be 18 or older to create an account. Children can use Tapsolutely only through a kid profile created and supervised by their parent or guardian.</p>
<h4>2. Your account</h4><p>Keep your password and kids' PINs private. You're responsible for activity in your account and your home. Tell us right away if you think someone has accessed it without permission.</p>
<h4>3. Plans and billing</h4><ul>
<li>The Free plan includes one home, up to 6 stickers, up to 2 people and your full tap history.</li>
<li>Tapsolutely Family costs $5.99 a month or $49.99 a year. Tapsolutely Caregiver costs $7.99 a month or $69.99 a year. Prices are in US dollars, plus any applicable tax. New subscribers get a 7-day free trial.</li>
<li>Subscriptions renew automatically until you cancel. Cancel any time before your renewal date in Settings → Your plan → Manage billing (or in your App Store or Google Play account if you subscribed there). You keep your plan until the end of the period you paid for.</li>
<li>Except where the law requires otherwise, payments are non-refundable. Prices may change with notice before your next renewal.</li></ul>
<h4>4. Stickers and phones</h4><p>Checking off a task requires tapping its sticker with a compatible phone that can read NFC. Stickers on metal surfaces need anti-metal stickers.</p>
<h4>5. Tapsolutely is a reminder and log, not an alarm or medical device</h4><p>Tapsolutely helps your household keep track of tasks. It is not a medical device, a medication management system, a safety or security system, or a substitute for supervision or professional care. Don't rely on it alone for medication, health, safety-critical or emergency needs. Notifications and alerts can be delayed or missed, for example if a phone is off, offline or has notifications turned off. In an emergency, call 911.</p>
<h4>6. Your content</h4><p>You own what you add to Tapsolutely, including sticker names, messages and photos. You give us permission to store it and show it to your home so we can run the service. Don't upload anything illegal, or photos of people outside your home without their permission.</p>
<h4>7. Fair use</h4><p>Don't misuse Tapsolutely: no hacking, reverse engineering, overloading our systems, or using it to harass or track anyone without their consent.</p>
<h4>8. Ending your account</h4><p>You can delete your account any time in Settings. We may suspend accounts that break these Terms, and we'll tell you why when we can.</p>
<h4>9. Disclaimers and liability</h4><p>Tapsolutely is provided "as is." To the extent the law allows, we aren't liable for indirect or consequential damages, and our total liability is limited to what you paid us in the 12 months before the claim.</p>
<h4>10. Governing law</h4><p>These Terms are governed by the laws of the State of ${CO.state}, without regard to its conflict-of-law rules.</p>
<h4>11. Apple</h4><p>If you got Tapsolutely from the App Store, these Terms are between you and ${CO.company}, not Apple. Apple has no obligation to provide support for Tapsolutely and is not responsible for it or for any claims about it.</p>
<h4>12. Contact</h4><p>${CO.company}, ${CO.address}. Email: ${CO.email}</p>`;
window.KNOWD_LEGAL = { CO, privacy, terms };
})();
