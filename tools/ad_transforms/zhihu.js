/* SPDX-License-Identifier: MIT
 * Advertising-only adaptation of app2smile/rules js/zhihu.js (topstory).
 * See licenses/app2smile-MIT.txt and research/sources.lock.json.
 * No ID conversions, UI modifications, notifications or payload logging.
 */
if (!successful(obj)) return false;
return filterRows('data', item => record(item) && item.type === 'feed_advert');
