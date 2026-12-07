// Ebba's blank jars: each is a button that says the shop's line when tapped, and a row with no line says nothing.
import assert from 'node:assert/strict';
import { blankRow } from '../../src/counter/make/labels';
import { FakeDocument, asDoc, asFake, type FakeElement } from '../dom';

const said: string[] = [];
const row = (line: string | null) => asFake(blankRow(asDoc(new FakeDocument()), { spent: 3, kept: null, forgotEbba: false, line }, (l) => said.push(l))[0] as HTMLElement);

const jars = row('The label is blank.').querySelectorAll<FakeElement>('.ebba-jar');
assert.equal(jars.length, 3);
assert.ok(jars.every((j) => j.tag === 'button' && j.attrs['aria-label'] === 'A blank label: a memory spent'), 'each jar is a named button');
jars[1]?.click();
assert.deepEqual(said, ['The label is blank.'], 'a tap says the line');

assert.ok(row(null).querySelectorAll<FakeElement>('.ebba-jar').every((j) => j.tag === 'span'), 'no line, nothing to tap');
